"""BrainBae matching (version 0.5): quiz answers + student data -> one partner.

1. Rules filter and score every student in data/students.csv (formula below).
2. The AI (Claude) picks the best of the top candidates and writes the reason.
   Without an API key, or if the AI call fails, the best rule-based match is used.

Scoring formula (0-100), written down after version 0.1:
  - 50  the partner can help with your "need help" subjects (share of them)
  - 20  skill barter: 10 per subject you can help the partner with (max 20)
  - 10  at least one shared time of day
  - 10  same study style
  - 10  same session length
  - minus up to 10 if the partner declined past requests (data/session_requests)
A shared language is required: students without one are not suggested.

AI rules from the specification: one partner, a score 0-100, a one-sentence
reason; the match starts only after the student sends a request; only first
name, year and field of study are ever shown.
"""

import json
import logging
import os

from pydantic import BaseModel

from data_store import load_students, partner_history, public_profile

log = logging.getLogger("brainbae.matcher")

MODEL = os.environ.get("BRAINBAE_MODEL", "claude-opus-5-5")
AI_CANDIDATES = 8  # how many top rule-based candidates the AI chooses from
IN_DEMAND_REQUESTS = 4  # a partner with this many requests is "in high demand"


def _overlap(mine, theirs):
    mine_lower = {x.lower() for x in mine}
    return [x for x in theirs if x.lower() in mine_lower]


def _join(items):
    if not items:
        return ""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------

def rule_score(quiz, student, history=None):
    """Score one student for the quiz answers. Returns a dict, score 0 = not a match."""
    they_help = _overlap(quiz["need_help"], student["can_help"])
    you_help = _overlap(quiz["can_help"], student["need_help"])
    languages = _overlap(quiz["languages"], student["languages"])
    times = _overlap(quiz["availability"], student["availability"])
    result = {"they_help": they_help, "you_help": you_help,
              "languages": languages, "times": times, "score": 0, "penalty": 0}
    if not they_help or not languages:
        return result

    score = 50 * len(they_help) / max(1, len(quiz["need_help"]))
    score += min(20, 10 * len(you_help))
    score += 10 if times else 0
    score += 10 if quiz["study_style"] == student["study_style"] else 0
    score += 10 if int(quiz["session_length"]) == student["session_length"] else 0

    past = (history or {}).get(student["id"])
    if past and past["confirmed"] + past["declined"]:
        result["penalty"] = round(10 * past["declined"] / (past["confirmed"] + past["declined"]))
    result["score"] = max(0, min(100, round(score) - result["penalty"]))
    return result


def rule_reason(quiz, student, r):
    name = student["first_name"]
    text = f"{name} is strong in {_join(r['they_help'])}, which you need help with"
    if r["you_help"]:
        text += f", and you can help {name} with {_join(r['you_help'])}"
    shared = []
    if r["times"]:
        shared.append(r["times"][0].lower())
    if quiz["study_style"] == student["study_style"]:
        shared.append(quiz["study_style"].lower())
    if int(quiz["session_length"]) == student["session_length"]:
        shared.append(f"{student['session_length']}-minute sessions")
    if shared:
        text += f"; you both prefer {_join(shared)}"
    return text + "."


def rank(quiz, exclude_ids=(), students=None, history=None):
    """All students who can help, best first: list of (student, rule result)."""
    students = students if students is not None else load_students()
    history = history if history is not None else partner_history()
    ranked = []
    for s in students:
        if s["id"] in exclude_ids:
            continue
        r = rule_score(quiz, s, history)
        if r["score"] > 0:
            ranked.append((s, r))
    ranked.sort(key=lambda item: (-item[1]["score"], item[0]["id"]))
    return ranked


# ---------------------------------------------------------------------------
# AI (Claude)
# ---------------------------------------------------------------------------

class AIMatch(BaseModel):
    student_id: int
    score: int
    reason: str


SYSTEM_PROMPT = """You are the matching assistant of BrainBae, a peer-learning web app \
for university students. BrainBae pairs a student who struggles in a subject with a student \
who is strong in it, so they can help each other (a skill barter).

Task: from the candidate list, choose the ONE best study partner for the user.

Judge a match in this order:
1. The partner can help with the user's "need help" subjects (the more, the better).
2. The user can help the partner back with the partner's "need help" subjects.
3. Shared time of day, study style and session length.
4. Past requests: prefer partners who confirm requests over partners who declined them.
Each candidate has a rule_score (0-100) computed with this same order; use it as a guide, \
but you may choose differently if the data shows a clearly better fit.

Rules:
- Choose a student_id only from the candidate list.
- score: an integer from 0 to 100 for how good the match is.
- reason: ONE short, friendly sentence to the user ("you"), naming the concrete subjects, \
e.g. "Maya is strong in Accounting, which you need, and you can help her with Statistics."
- Use only the partner's first name. Never invent facts that are not in the data.
- Never give advice about mental health or anything outside study matching."""


# Models that accept server-side fallbacks: if Claude's safety classifier declines a
# request, the API answers with a fallback model instead of returning a refusal.
_FALLBACK_MODELS = ("claude-opus-5-5", "claude-opus-5", "claude-fable-5-2", "claude-fable-5-1",
                    "claude-sonnet-5-5")


def fallback_options():
    if MODEL in _FALLBACK_MODELS:
        return {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
    return {}


def _ai_client():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        import anthropic
    except ImportError:
        return None
    return anthropic.Anthropic(timeout=30.0, max_retries=1)


def ai_pick(quiz, candidates, history):
    """Ask Claude to choose among candidates. Returns (student, score, reason) or None."""
    client = _ai_client()
    if client is None or not candidates:
        return None
    import anthropic

    payload = {
        "user": {
            "need_help_with": quiz["need_help"],
            "can_help_with": quiz["can_help"],
            "available": quiz["availability"],
            "languages": quiz["languages"],
            "study_style": quiz["study_style"],
            "session_length_minutes": int(quiz["session_length"]),
        },
        "candidates": [
            {
                "student_id": s["id"],
                "first_name": s["first_name"],
                "year": s["year"],
                "field": s["field"],
                "can_help_with": s["can_help"],
                "need_help_with": s["need_help"],
                "available": s["availability"],
                "languages": s["languages"],
                "study_style": s["study_style"],
                "session_length_minutes": s["session_length"],
                "past_requests": history.get(s["id"], {"confirmed": 0, "declined": 0, "pending": 0}),
                "rule_score": r["score"],
            }
            for s, r in candidates
        ],
    }
    try:
        response = client.beta.messages.parse(
            model=MODEL,
            max_tokens=4000,
            system=SYSTEM_PROMPT,
            output_config={"effort": "low"},  # short task: keep it fast
            output_format=AIMatch,
            messages=[{"role": "user", "content": "Find the best study partner for this user.\n\n"
                       + json.dumps(payload, indent=2)}],
            **fallback_options(),
        )
    except anthropic.RateLimitError:
        log.warning("AI rate limited; using rule-based matching")
        return None
    except anthropic.APIStatusError as e:
        log.warning("AI error %s; using rule-based matching", e.status_code)
        return None
    except anthropic.APIConnectionError:
        log.warning("Could not reach the AI; using rule-based matching")
        return None
    except Exception as e:  # e.g. an answer that does not fit AIMatch: the rules still work
        log.warning("AI answer not usable (%s); using rule-based matching", type(e).__name__)
        return None

    if response.stop_reason == "refusal" or response.parsed_output is None:
        log.warning("AI gave no usable answer (%s)", response.stop_reason)
        return None
    pick = response.parsed_output
    by_id = {s["id"]: s for s, _ in candidates}
    if pick.student_id not in by_id:
        log.warning("AI picked a student outside the candidates: %s", pick.student_id)
        return None
    return by_id[pick.student_id], max(0, min(100, pick.score)), pick.reason.strip()


# ---------------------------------------------------------------------------
# Entry point used by the app
# ---------------------------------------------------------------------------

def find_match(quiz, exclude_ids=(), use_ai=True):
    """Best next partner for the quiz answers, or None when nobody is left."""
    history = partner_history()
    ranked = rank(quiz, set(exclude_ids), history=history)
    if not ranked:
        return None

    ai_result = ai_pick(quiz, ranked[:AI_CANDIDATES], history) if use_ai else None
    if ai_result:
        student, score, reason = ai_result
        source = "ai"
        r = next(r for s, r in ranked if s["id"] == student["id"])
    else:
        student, r = ranked[0]
        score, reason, source = r["score"], rule_reason(quiz, student, r), "rules"

    past = history.get(student["id"], {"confirmed": 0, "declined": 0, "pending": 0, "total": 0})
    return {
        "student": public_profile(student),
        "they_help": r["they_help"],
        "you_help": r["you_help"],
        "languages": r["languages"],
        "times": r["times"],
        "score": score,
        "rule_score": r["score"],
        "reason": reason,
        "source": source,
        "confirmed_sessions": past["confirmed"],
        "in_demand": past["total"] >= IN_DEMAND_REQUESTS,
        "candidates_left": len(ranked) - 1,
    }
