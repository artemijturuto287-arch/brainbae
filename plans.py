"""BrainBae plans: Free (with ads) and Pro (subscription), from our business model.

  Free  ads, 3 sessions per month, 1-hour sessions only
  Pro   no ads, unlimited sessions, 45 min / 1 hour / 2 hours, priority requests

There are no accounts yet, so the visitor's plan and this month's request count live
in Flask's session cookie. The cookie is signed: the browser can read it but cannot
change it, and the limits are checked on the server. Clearing the cookies starts
again on Free; accounts in the final version close that gap.

Payments are not open yet (early access): the app shows the real prices, never asks
for card details and charges nothing.
"""

import calendar
import hashlib
import hmac
import os
import secrets
from datetime import date

from clock import today

FREE_SESSIONS_PER_MONTH = 3
FREE_LENGTHS = [60]              # minutes
ALL_LENGTHS = [45, 60, 120]      # Pro can choose any of them
LENGTH_LABELS = {45: "45 min", 60: "1 hour", 120: "2 hours"}

# (id, months, name, price in USD) - the table from our business model
_TERMS = [
    ("1m", 1, "1 month", 8.99),
    ("3m", 3, "3 months", 23.99),
    ("6m", 6, "6 months", 42.99),
    ("9m", 9, "9 months", 54.99),
    ("12m", 12, "1 year", 69.99),
    ("24m", 24, "2 years", 119.99),
]
_MONTHLY = _TERMS[0][3]
DEFAULT_TERM = "9m"              # the academic year
TERM_TAGS = {"9m": "Academic year", "24m": "Lowest monthly price"}

TERMS = [{
    "id": tid, "months": months, "name": name, "price": f"{price:.2f}",
    "per_month": f"{price / months:.2f}",
    "discount": round(100 * (1 - price / months / _MONTHLY)),
    "saves": f"{_MONTHLY * months - price:.2f}",
    "tag": TERM_TAGS.get(tid, ""),
} for tid, months, name, price in _TERMS]
TERMS_BY_ID = {t["id"]: t for t in TERMS}


def session_key():
    """Key that signs the plan cookie. Never in the code: the repository is public.

    BRAINBAE_SECRET_KEY if set; otherwise derived (one way) from another secret the
    server already has, so plans survive a restart; otherwise random for this run.
    """
    own = os.environ.get("BRAINBAE_SECRET_KEY", "").strip()
    if own:
        return own
    for name in ("ANTHROPIC_API_KEY", "MAKE_WEBHOOK_URL"):
        value = os.environ.get(name, "").strip()
        if value:
            return hmac.new(value.encode(), b"brainbae plan cookie v1", hashlib.sha256).hexdigest()
    return secrets.token_hex(32)


def add_months(day, months):
    """Same day of the month later, or the last day of a shorter month."""
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def _pretty(day):
    return f"{day.day} {day:%B %Y}"


def _used_this_month(session):
    usage = session.get("usage") or {}
    return usage.get("count", 0) if usage.get("month") == f"{today():%Y-%m}" else 0


def current(session):
    """The visitor's plan as the pages and the API need it."""
    term = TERMS_BY_ID.get(session.get("pro_term"))
    until = None
    if term:
        try:
            until = date.fromisoformat(session.get("pro_until", ""))
        except ValueError:
            until = None
    pro = until is not None and until >= today()
    used = _used_this_month(session)
    return {
        "id": "pro" if pro else "free",
        "pro": pro,
        "name": "BrainBae Pro" if pro else "Free",
        "term": term if pro else None,
        "until": _pretty(until) if pro else "",
        "lengths": ALL_LENGTHS if pro else FREE_LENGTHS,
        "used": used,
        "limit": None if pro else FREE_SESSIONS_PER_MONTH,
        "left": None if pro else max(0, FREE_SESSIONS_PER_MONTH - used),
    }


def subscribe(session, term_id):
    """Start Pro today for the chosen term. Returns the new plan, or None for an unknown term."""
    term = TERMS_BY_ID.get(term_id) if isinstance(term_id, str) else None
    if term is None:
        return None
    session.permanent = True
    session["pro_term"] = term["id"]
    session["pro_until"] = add_months(today(), term["months"]).isoformat()
    return current(session)


def cancel(session):
    session.pop("pro_term", None)
    session.pop("pro_until", None)
    return current(session)


def count_request(session):
    """Count one sent session request in this month."""
    session.permanent = True
    session["usage"] = {"month": f"{today():%Y-%m}", "count": _used_this_month(session) + 1}
