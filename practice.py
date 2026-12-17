"""Practice tasks: a key idea and three short tasks to prepare for a session.

Shown after a student sends a request, and when no partner fits the answers
(testers asked for "more practice or explanations").

With an ANTHROPIC_API_KEY, Claude writes the tasks for the subject and the level
(years 1-2 or 3-5). Without a key, or if the AI fails or is slow, the ready-made
set from data/practice.json is used, so the student always gets tasks.

Cost and safety: the only input is a subject from our list and the level, so
there is no free text to attack and no personal data is sent. Every AI set is
kept in memory, so there are at most 2 AI calls per subject after a server start.
"""

import logging
import threading
import time

from pydantic import BaseModel

from data_store import load_practice
from matcher import MODEL, _ai_client, fallback_options

log = logging.getLogger("brainbae.practice")

TASKS = 3
AI_TIMEOUT = 20         # seconds; after that the student gets the ready-made set
PAUSE_AFTER_ERROR = 60  # seconds without new AI calls after a failed one
LEVELS = {"first": "first or second year of a bachelor's degree",
          "later": "third year or later"}

_lock = threading.Lock()
_ai_sets = {}           # (subject, level) -> {"idea", "tasks"}
_running = set()        # keys another visitor is already waiting for
_pause_until = 0.0


class Task(BaseModel):
    title: str
    task: str
    hint: str


class PracticeSet(BaseModel):
    idea: str
    tasks: list[Task]


SYSTEM_PROMPT = """You write warm-up practice for BrainBae, an app where university students \
help each other with their subjects. The student finds this subject hard and asked for help \
with it, and will soon meet a partner who is strong in it. Before that, the student works alone \
for about 15 minutes. The aim is to warm up and gain confidence, not to be tested.

Write for the subject and level you are given:
- idea: one basic idea of the subject that everything else builds on, explained in one or two \
short sentences (at most 35 words).
- tasks: exactly three tasks from an introductory course. The first can be done by someone in \
the first two weeks of the course, the second is a normal exercise from the first half of the \
course, and the third is one step harder. No advanced topics, special cases or trick questions. \
For the third year or later, the third task may come from a follow-up course. Each task has a \
title (two to five words), the task itself (at most 60 words) and a hint (one or two short \
sentences).

Rules:
- Each task can be done with pen and paper or a laptop in about five minutes, needs no other \
material, and contains every number or text it needs.
- Solve each task yourself before you write it. The numbers must work out and the answer must \
be clear.
- Never ask the student to find mistakes in a text or in code, and never say how many correct \
answers there are, unless you have counted them and the count is certain.
- The hint helps the student to start. It never gives the answer.
- Write in plain, friendly English. For a language subject, explain in English and put the \
examples in that language.
- Plain text only, no Markdown. Put program code on its own lines."""


def level_of(year):
    return "first" if year in (1, 2) else "later"


def _ask_claude(client, subject, level):
    response = client.with_options(timeout=AI_TIMEOUT, max_retries=0).beta.messages.parse(
        model=MODEL,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        output_config={"effort": "low"},  # the student is waiting
        output_format=PracticeSet,
        messages=[{"role": "user", "content": f"Subject: {subject}\nLevel: {LEVELS[level]}"}],
        **fallback_options(),
    )
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise ValueError(f"no usable answer ({response.stop_reason})")
    result = response.parsed_output.model_dump()
    texts = [result["idea"]] + [v for t in result["tasks"] for v in t.values()]
    if len(result["tasks"]) != TASKS or not all(v.strip() for v in texts):
        raise ValueError("incomplete set")
    return result


def practice_for(subject, year):
    """Practice for one of our subjects: {"subject", "source": "ai" | "ready", "idea", "tasks"}."""
    global _pause_until
    key = (subject, level_of(year))
    ready = {"subject": subject, "source": "ready", **load_practice()[subject]}
    client = _ai_client()
    with _lock:
        if key in _ai_sets:
            return {"subject": subject, "source": "ai", **_ai_sets[key]}
        if client is None or key in _running or time.monotonic() < _pause_until:
            return ready
        _running.add(key)
    try:
        result = _ask_claude(client, *key)
    except Exception as e:  # API error, timeout or an unusable answer: the ready set still works
        log.warning("Practice for %s: AI not used (%s: %s)", subject, type(e).__name__, e)
        with _lock:
            _pause_until = time.monotonic() + PAUSE_AFTER_ERROR
        return ready
    finally:
        with _lock:
            _running.discard(key)
    with _lock:
        _ai_sets[key] = result
    return {"subject": subject, "source": "ai", **result}
