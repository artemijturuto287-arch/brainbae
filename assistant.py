"""Ask BrainBae: a small chat that answers questions about BrainBae.

Claude answers only from the knowledge base (data/knowledge_base.md) under the
instructions in prompts/ask_brainbae.md. Both are sent as one fixed system prompt,
which Claude caches, so a conversation costs little after the first message.

Protections (see also the "Safety rules" in the instructions):
- a message is at most MAX_MESSAGE_CHARS characters;
- only the last HISTORY_MESSAGES messages are sent, so a long chat never pushes the
  instructions out and never grows the cost;
- the history lives on the server, so a visitor can't slip in fake assistant turns;
- per-visitor, all-visitor and per-day message limits protect the API budget
  (the visitor's address comes from a header the client cannot forge, see app.py);
- no student data is in the prompt, so the chat cannot leak it;
- answers are shown as plain text in the page (never as HTML).
"""

import logging
import os
import secrets
import threading
import time
from collections import OrderedDict, deque
from pathlib import Path

from clock import now, today
from matcher import MODEL, _ai_client, fallback_options

log = logging.getLogger("brainbae.assistant")

ROOT = Path(__file__).parent
INSTRUCTIONS_FILE = ROOT / "prompts" / "ask_brainbae.md"
KNOWLEDGE_FILE = ROOT / "data" / "knowledge_base.md"

MAX_MESSAGE_CHARS = 500
HISTORY_MESSAGES = 10            # last 5 questions and 5 answers
MAX_OUTPUT_TOKENS = 2000         # short answers; also caps the cost of one reply
EFFORT = "low"                   # FAQ-style chat does not need deep thinking
CONVERSATION_TTL = 3600          # forget a conversation after 1 hour without messages
MAX_CONVERSATIONS = 500
VISITOR_LIMIT = (20, 600)        # 20 messages per 10 minutes per visitor
GLOBAL_LIMIT = (60, 600)         # 60 messages per 10 minutes for all visitors together
DAILY_LIMIT = int(os.environ.get("BRAINBAE_CHAT_DAILY_LIMIT", "200"))

OFF_TOPIC_REPLY = ("I can't help with that. I can answer questions about BrainBae: "
                   "the quiz, matching, session requests, privacy and our rules.")


class ChatError(Exception):
    """A problem to show to the user, with an HTTP status."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


# ------------------------------------------------------------------ prompt

_system_prompt = None


def system_prompt():
    """Knowledge base first (long documents go at the top), then the instructions."""
    global _system_prompt
    if _system_prompt is None:
        knowledge = KNOWLEDGE_FILE.read_text(encoding="utf-8").strip()
        instructions = INSTRUCTIONS_FILE.read_text(encoding="utf-8").strip()
        _system_prompt = f"<knowledge_base>\n{knowledge}\n</knowledge_base>\n\n{instructions}"
    return _system_prompt


def enabled():
    return _ai_client() is not None


# ------------------------------------------------------------- state

_lock = threading.Lock()
_conversations = OrderedDict()          # id -> {"messages": [...], "seen": monotonic}
_visitors = {}                          # visitor -> times of recent messages
_recent = deque()                       # times of all recent messages
_daily = {"day": None, "count": 0}
stats = {"replies": 0, "refusals": 0, "errors": 0, "last_usage": None, "last_at": None}


def _forget_old(clock):
    while _conversations:
        cid, conv = next(iter(_conversations.items()))
        if clock - conv["seen"] < CONVERSATION_TTL and len(_conversations) <= MAX_CONVERSATIONS:
            break
        _conversations.pop(cid)


def _take_quota(visitor, clock):
    """Count one message against the visitor, all-visitor and daily limits, or raise ChatError.

    The all-visitor limit bounds the cost even if someone fakes many addresses.
    """
    limit, window = VISITOR_LIMIT
    times = _visitors.get(visitor) or deque()
    while times and clock - times[0] > window:
        times.popleft()
    if len(times) >= limit:
        raise ChatError("You're sending messages very fast. Please wait a few minutes.", 429)
    all_limit, all_window = GLOBAL_LIMIT
    while _recent and clock - _recent[0] > all_window:
        _recent.popleft()
    if len(_recent) >= all_limit:
        raise ChatError("Ask BrainBae is very busy right now. Please try again in a few minutes.", 429)
    day = today().isoformat()
    if _daily["day"] != day:
        _daily.update(day=day, count=0)
    if _daily["count"] >= DAILY_LIMIT:
        raise ChatError("Ask BrainBae has answered all the questions it can for today. "
                        "Please come back tomorrow.", 429)
    times.append(clock)
    _visitors[visitor] = times
    _recent.append(clock)
    _daily["count"] += 1
    if len(_visitors) > 200:  # forget visitors with no recent messages
        for key in [k for k, v in _visitors.items() if not v or clock - v[-1] > window]:
            del _visitors[key]


# ------------------------------------------------------------- chat

def ask(conversation_id, message, visitor):
    """Answer one user message. Returns {"conversation_id", "reply"}."""
    client = _ai_client()
    if client is None:
        raise ChatError("Ask BrainBae is offline: the AI is not connected.", 503)

    text = str(message or "").strip()
    if not text:
        raise ChatError("Please type a question.")
    if len(text) > MAX_MESSAGE_CHARS:
        raise ChatError(f"Please keep your question under {MAX_MESSAGE_CHARS} characters.")

    with _lock:
        clock = time.monotonic()
        _forget_old(clock)
        _take_quota(visitor, clock)
        conv = _conversations.get(str(conversation_id or ""))
        if conv is None:
            conversation_id = secrets.token_urlsafe(12)
            conv = {"messages": [], "seen": clock}
            _conversations[conversation_id] = conv
        conv["seen"] = clock
        _conversations.move_to_end(conversation_id)
        # Plain-text history only (no thinking blocks), cut to the last messages,
        # always starting with a user message.
        history = conv["messages"][-(HISTORY_MESSAGES - 1):]
        while history and history[0]["role"] != "user":
            history = history[1:]
        messages = history + [{"role": "user", "content": text}]

    reply = _call_claude(client, messages)

    with _lock:
        conv["messages"] += [{"role": "user", "content": text},
                             {"role": "assistant", "content": reply}]
        conv["messages"] = conv["messages"][-HISTORY_MESSAGES:]
    return {"conversation_id": conversation_id, "reply": reply}


def _call_claude(client, messages):
    import anthropic

    try:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=[{"type": "text", "text": system_prompt(),
                     "cache_control": {"type": "ephemeral"}}],
            messages=messages,
            output_config={"effort": EFFORT},
            **fallback_options(),   # see matcher.py
        )
    except anthropic.RateLimitError:
        stats["errors"] += 1
        raise ChatError("Ask BrainBae is busy right now. Please try again in a minute.", 503)
    except anthropic.APIStatusError as e:
        stats["errors"] += 1
        log.warning("Ask BrainBae: API error %s (%s)", e.status_code, getattr(e, "request_id", ""))
        raise ChatError("Ask BrainBae could not answer just now. Please try again.", 502)
    except anthropic.APIConnectionError:
        stats["errors"] += 1
        log.warning("Ask BrainBae: could not reach the API")
        raise ChatError("Ask BrainBae could not reach the AI. Please try again.", 502)

    usage = response.usage
    stats["last_usage"] = {
        "input_tokens": usage.input_tokens,
        "cache_read_input_tokens": usage.cache_read_input_tokens or 0,
        "cache_creation_input_tokens": usage.cache_creation_input_tokens or 0,
        "output_tokens": usage.output_tokens,
    }
    stats["last_at"] = now().strftime("%Y-%m-%d %H:%M")

    if response.stop_reason == "refusal":
        stats["refusals"] += 1
        return OFF_TOPIC_REPLY
    reply = "\n".join(b.text for b in response.content if b.type == "text").strip()
    if not reply:
        stats["errors"] += 1
        raise ChatError("Ask BrainBae could not answer just now. Please try again.", 502)
    stats["replies"] += 1
    return reply


# ------------------------------------------------------- context window

_context = {}


def context_report():
    """Size of the fixed prompt against the model's context window (for /check).

    Counted once with the token-counting endpoint and the Models API; None without a key.
    """
    if _context:
        return _context
    client = _ai_client()
    if client is None:
        return None
    import anthropic

    try:
        counted = client.messages.count_tokens(
            model=MODEL, system=system_prompt(),
            messages=[{"role": "user", "content": "Hi"}])
        window = client.models.retrieve(MODEL).max_input_tokens
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
        log.warning("Ask BrainBae: could not count tokens (%s)", e)
        return None
    _context.update(prompt_tokens=counted.input_tokens, window=window,
                    share=round(100 * counted.input_tokens / window, 2) if window else None)
    return _context


def knowledge_faq():
    """The FAQ from the knowledge base as (question, answer) pairs, for the offline page."""
    pairs, question, answer = [], None, []
    for line in KNOWLEDGE_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("Q: "):
            if question:
                pairs.append((question, " ".join(answer)))
            question, answer = line[3:].strip(), []
        elif line.startswith("A: ") and question:
            answer = [line[3:].strip()]
        elif question and answer and line.strip():
            answer.append(line.strip())
    if question:
        pairs.append((question, " ".join(answer)))
    return pairs
