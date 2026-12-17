"""BrainBae version 0.5 - web server.

Screens:
  /          Start
  /quiz      Quick quiz (5 questions)
  /match     Suggested study partner (AI, or rules as a fallback)
  /request   Session request: date + 1-3 time slots
  /requests  All session requests (team history + new ones)
  /check     Manual check: 5 test profiles + data checks
  /ask       Ask BrainBae (help chat)
  /pricing   Free and Pro plans, the visitor's plan
  /checkout  Order summary and start of Pro (early access: nothing is charged)

API used by the screens:
  POST /api/match     quiz answers -> best partner, score, reason
  POST /api/request   session request -> saved to CSV + sent to Make
  POST /api/ask       help chat message -> answer
  POST /api/practice  subject -> key idea and three practice tasks (AI, or a ready set)
  POST /api/subscribe plan term -> Pro starts (signed cookie)
  POST /api/cancel    back to the Free plan

Run:  python app.py   then open http://127.0.0.1:5050
"""

import logging
import os
import re
import threading
import time
from datetime import date, timedelta

from flask import Flask, jsonify, render_template, request, session

from local_env import load_env_file

load_env_file()  # .env settings must be loaded before the modules below read them

from clock import now, today
import assistant
import plans
from automation import fetch_sheet_requests, make_read_url, make_webhook_url, send_to_make
from check_matches import run_checks
from data_store import (add_missing_requests, data_checks, load_requests, load_students,
                        save_request, students_by_id)
from matcher import _ai_client, find_match, rule_score
from options import (FIELDS, LANGUAGES, SESSION_LENGTHS, STUDY_STYLES, SUBJECTS, TIME_SLOTS,
                     TIMES, YEARS)
from practice import practice_for

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("brainbae.app")

app = Flask(__name__)
app.secret_key = plans.session_key()
app.config.update(
    SESSION_COOKIE_NAME="brainbae_plan",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")),  # Render serves HTTPS only
    PERMANENT_SESSION_LIFETIME=timedelta(days=750),        # longer than the 2-year plan
)

MAX_DAYS_AHEAD = 60
NAME_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿĀ-žА-яЁё' -]{1,40}$")


def json_body():
    """The JSON object sent by the page; {} when it is missing or not an object."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _pick_list(value, allowed):
    """Keep only allowed values, in the allowed order, without duplicates."""
    if not isinstance(value, list):
        return []
    chosen = {v for v in value if isinstance(v, str)}
    return [a for a in allowed if a in chosen]


def clean_quiz(data):
    quiz = {
        "need_help": _pick_list(data.get("need_help"), SUBJECTS),
        "can_help": _pick_list(data.get("can_help"), SUBJECTS),
        "availability": _pick_list(data.get("availability"), TIMES),
        "languages": _pick_list(data.get("languages"), LANGUAGES),
        "study_style": data.get("study_style") if data.get("study_style") in STUDY_STYLES else "",
        "session_length": data.get("session_length") if data.get("session_length") in SESSION_LENGTHS else 0,
    }
    errors = []
    if not quiz["need_help"]:
        errors.append("Choose at least one subject you need help with.")
    if not quiz["can_help"]:
        errors.append("Choose at least one subject you can help with.")
    if set(quiz["need_help"]) & set(quiz["can_help"]):
        errors.append("A subject cannot be in both lists.")
    if not quiz["availability"]:
        errors.append("Choose when you can meet.")
    if not quiz["languages"]:
        errors.append("Choose at least one language.")
    if not quiz["study_style"]:
        errors.append("Choose a study style.")
    if not quiz["session_length"]:
        errors.append("Choose a session length.")
    return quiz, errors


def plan_error(quiz, plan):
    """Why the plan does not allow these quiz answers, or ""."""
    if quiz["session_length"] in plan["lengths"]:
        return ""
    label = plans.LENGTH_LABELS[quiz["session_length"]]
    return f"Sessions of {label} are part of BrainBae Pro. The Free plan has 1-hour sessions."


# ------------------- after a restart: restore from the sheet -------------
# The free server resets data/ to the GitHub version when it restarts, but
# the Google Sheet (filled by Make) keeps every request. Before the first page
# after a start, the app adds the missing requests back, so request ids
# continue (no second R037) and the Requests page shows everything.

SYNC_RETRY_SECONDS = 120
_sync_lock = threading.Lock()
_sync = {"done": False, "last_try": None, "added": [], "at": None}


@app.before_request
def restore_requests_from_sheet():
    if _sync["done"] or not make_read_url() or app.config.get("DEMO_MODE"):
        return
    if request.path.startswith("/static/"):
        return
    with _sync_lock:  # other requests wait here, so no new id is given out before the sync
        tick = time.monotonic()
        if _sync["done"] or (_sync["last_try"] is not None
                             and tick - _sync["last_try"] < SYNC_RETRY_SECONDS):
            return
        _sync["last_try"] = tick
        rows = fetch_sheet_requests()
        if rows is None:
            return  # try again in a few minutes; the app keeps working meanwhile
        _sync["added"] = add_missing_requests(rows)
        _sync["at"] = now().strftime("%Y-%m-%d %H:%M")
        _sync["done"] = True
        log.info("Google Sheet has %d requests; added back %d: %s",
                 len(rows), len(_sync["added"]), ", ".join(_sync["added"]) or "none")


# ----------------------------- screens -----------------------------------

@app.context_processor
def inject_status():
    return {"ai_on": _ai_client() is not None, "make_on": bool(make_webhook_url()),
            "demo_mode": app.config.get("DEMO_MODE", False),
            "plan": plans.current(session), "free_limit": plans.FREE_SESSIONS_PER_MONTH}


@app.get("/")
def start():
    return render_template("start.html", student_count=len(load_students()))


@app.get("/quiz")
def quiz_page():
    return render_template("quiz.html", subjects=SUBJECTS, times=TIMES, languages=LANGUAGES,
                           styles=STUDY_STYLES, lengths=SESSION_LENGTHS,
                           length_labels=plans.LENGTH_LABELS, free_lengths=plans.FREE_LENGTHS)


@app.get("/pricing")
def pricing_page():
    return render_template("pricing.html", terms=plans.TERMS, default_term=plans.DEFAULT_TERM)


@app.get("/checkout")
def checkout_page():
    return render_template("checkout.html", terms=plans.TERMS, default_term=plans.DEFAULT_TERM)


@app.get("/match")
def match_page():
    return render_template("match.html")


@app.get("/request")
def request_page():
    day = today()
    return render_template("request.html", slots=TIME_SLOTS, fields=FIELDS, years=YEARS,
                           min_date=day.isoformat(),
                           max_date=(day + timedelta(days=MAX_DAYS_AHEAD)).isoformat())


@app.get("/requests")
def requests_page():
    rows = list(reversed(load_requests()))
    counts = {"pending": 0, "confirmed": 0, "declined by partner": 0}
    for r in rows:
        if r.get("status") in counts:
            counts[r["status"]] += 1
    return render_template("requests.html", rows=rows, counts=counts)


@app.get("/ask")
def ask_page():
    return render_template("ask.html", ask_on=assistant.enabled(), faq=assistant.knowledge_faq(),
                           max_chars=assistant.MAX_MESSAGE_CHARS)


@app.get("/check")
def check_page():
    findings = data_checks()
    if _sync["done"]:
        added = ", ".join(_sync["added"]) or "none were missing"
        findings.insert(0, ("info", f"Requests checked against the Google Sheet at {_sync['at']} "
                                    f"(after the server started); added back: {added}."))
    elif make_read_url():
        findings.insert(0, ("warn", "Could not read the Google Sheet yet; trying again in a few minutes."))
    chat = None
    if assistant.enabled():
        chat = {"context": assistant.context_report(), "stats": assistant.stats,
                "history": assistant.HISTORY_MESSAGES, "max_chars": assistant.MAX_MESSAGE_CHARS,
                "daily": assistant.DAILY_LIMIT, "model": assistant.MODEL,
                "visitor_limit": assistant.VISITOR_LIMIT[0], "global_limit": assistant.GLOBAL_LIMIT[0],
                "visitor_source": visitor_address()[1]}
    return render_template("check.html", results=run_checks(use_ai=False), findings=findings,
                           chat=chat)


# ------------------------------- API -------------------------------------

@app.post("/api/match")
def api_match():
    data = json_body()
    quiz, errors = clean_quiz(data)
    if errors:
        return jsonify(error=" ".join(errors)), 400
    blocked = plan_error(quiz, plans.current(session))
    if blocked:
        return jsonify(error=blocked, upgrade=True), 403
    exclude = [i for i in data.get("exclude", []) if isinstance(i, int)]
    return jsonify(match=find_match(quiz, exclude))


def visitor_address():
    """The visitor's address for the chat limits, and where it came from.

    Render runs behind Cloudflare, which sets CF-Connecting-IP to the real address.
    The first entry of X-Forwarded-For is NOT used: the client can write it itself,
    and our attack tests showed that a forged one got around the per-visitor limit.
    Without Cloudflare, the last X-Forwarded-For entry (added by the nearest proxy)
    is used, and locally the address of the connection.
    """
    cloudflare = request.headers.get("CF-Connecting-IP", "").strip()
    if cloudflare:
        return cloudflare, "CF-Connecting-IP"
    forwarded = [a.strip() for a in request.headers.get("X-Forwarded-For", "").split(",") if a.strip()]
    if forwarded:
        return forwarded[-1], "X-Forwarded-For (last entry)"
    return request.remote_addr or "?", "connection"


@app.post("/api/ask")
def api_ask():
    data = json_body()
    visitor, _ = visitor_address()
    try:
        result = assistant.ask(data.get("conversation_id"), data.get("message"), visitor)
    except assistant.ChatError as e:
        return jsonify(error=e.message), e.status
    return jsonify(result)


@app.post("/api/practice")
def api_practice():
    data = json_body()
    subject, year = data.get("subject"), data.get("year")
    if subject not in SUBJECTS:
        return jsonify(error="Choose one of the subjects in the quiz."), 400
    return jsonify(practice=practice_for(subject, year if year in YEARS else YEARS[0]))


@app.post("/api/subscribe")
def api_subscribe():
    data = json_body()
    plan = plans.subscribe(session, data.get("term"))
    if plan is None:
        return jsonify(error="Choose one of the Pro plans."), 400
    return jsonify(plan=plan)


@app.post("/api/cancel")
def api_cancel():
    request.get_json()  # JSON only: a form on another site cannot cancel the plan
    return jsonify(plan=plans.cancel(session))


@app.post("/api/request")
def api_request():
    data = json_body()
    quiz, errors = clean_quiz(data.get("quiz") or {})
    if errors:
        return jsonify(error="Please take the quiz again: " + " ".join(errors)), 400
    plan = plans.current(session)
    blocked = plan_error(quiz, plan)
    if not blocked and plan["left"] == 0:
        blocked = (f"You have used all {plan['limit']} sessions of the Free plan this month. "
                   "BrainBae Pro has unlimited sessions.")
    if blocked:
        return jsonify(error=blocked, upgrade=True), 403

    partner = students_by_id().get(data.get("partner_id"))
    if partner is None:
        return jsonify(error="Unknown study partner."), 404

    name = str(data.get("first_name", "")).strip()
    year = data.get("year")
    field = data.get("field")
    subject = data.get("subject")
    slots = data.get("time_slots") if isinstance(data.get("time_slots"), list) else []
    slots = [s for s in slots if s]

    problems = []
    if not NAME_RE.match(name):
        problems.append("Enter your first name (letters only).")
    if year not in YEARS:
        problems.append("Choose your year of study.")
    if field not in FIELDS:
        problems.append("Choose your field of study.")
    if subject not in partner["can_help"] or subject not in quiz["need_help"]:
        problems.append("Choose a subject this partner can help you with.")
    try:
        session_date = date.fromisoformat(str(data.get("session_date", "")))
        if not today() <= session_date <= today() + timedelta(days=MAX_DAYS_AHEAD):
            problems.append(f"Pick a date between today and {MAX_DAYS_AHEAD} days from now.")
    except ValueError:
        session_date = None
        problems.append("Pick a date for the session.")
    if not 1 <= len(slots) <= 3 or any(s not in TIME_SLOTS for s in slots):
        problems.append("Choose one to three time slots.")
    elif len(set(slots)) != len(slots):
        problems.append("Each time slot must be different.")
    if problems:
        return jsonify(error=" ".join(problems)), 400

    rules = rule_score(quiz, partner)
    try:
        score = max(0, min(100, int(data.get("match_score"))))
    except (TypeError, ValueError):
        score = rules["score"]
    shown = data.get("matches_shown")
    shown = shown if isinstance(shown, int) and 1 <= shown <= 50 else 1
    slots = sorted(slots)
    shared_languages = rules["languages"] or quiz["languages"]

    record = save_request({
        "requester_first_name": name.title(),
        "requester_year": year,
        "requester_field": field,
        "partner_id": partner["id"],
        "partner_first_name": partner["first_name"],
        "subject": subject,
        "match_score": score,
        "matches_shown_before_accept": shown,
        "status": "pending",
        "session_date": session_date.isoformat(),
        "time_slot_1": slots[0],
        "time_slot_2": slots[1] if len(slots) > 1 else "",
        "time_slot_3": slots[2] if len(slots) > 2 else "",
        "session_length": quiz["session_length"],
        "language": shared_languages[0],
        "matched_by": "ai" if data.get("matched_by") == "ai" else "rules",
        "priority": "pro" if plan["pro"] else "",
    })
    plans.count_request(session)
    make_status = send_to_make(record)
    return jsonify(request=record, make=make_status, plan=plans.current(session))


if __name__ == "__main__":
    # Port 5050: on macOS port 5000 is often taken by AirPlay Receiver.
    app.run(debug=True, port=int(os.environ.get("PORT", 5050)))
