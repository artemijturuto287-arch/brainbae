"""Reading and writing BrainBae's data files.

data/students.csv          38 sample student profiles (the people we match with)
data/session_requests.csv  every session request: the team's history (R001-R034)
                           plus the new requests sent from the app
data/practice.json         ready-made practice tasks, one set per subject

Each file can also be an Excel file with the same name (students.xlsx,
session_requests.xlsx): if it exists, it is used instead of the CSV.
A title row above the header (as in our Excel export) is skipped.
"""

import csv
import json
import logging
import re
import threading
from pathlib import Path

from clock import now
from options import LANGUAGES, REQUEST_STATUSES, STUDY_STYLES, SUBJECTS, TIMES

log = logging.getLogger("brainbae.data")

DATA_DIR = Path(__file__).parent / "data"

STUDENT_COLUMNS = [
    "id", "first_name", "year", "field", "can_help", "need_help",
    "availability", "languages", "study_style", "session_length",
]

# The first 11 columns are the ones in the team's Excel "brainbae_session_requests".
REQUEST_COLUMNS = [
    "request_id", "timestamp", "requester_first_name", "requester_year",
    "requester_field", "partner_id", "partner_first_name", "subject",
    "match_score", "matches_shown_before_accept", "status",
    # new in version 0.5 (the session request screen):
    "session_date", "time_slot_1", "time_slot_2", "time_slot_3",
    "session_length", "language", "matched_by",
    # "pro" when the request was sent with BrainBae Pro (answered first):
    "priority",
]

_write_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Generic table reader (CSV or Excel)
# ---------------------------------------------------------------------------

def _rows_from_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [row for row in csv.reader(f)]


def _rows_from_xlsx(path):
    from openpyxl import load_workbook  # only needed when an .xlsx is used

    sheet = load_workbook(path, read_only=True, data_only=True).worksheets[0]
    return [["" if v is None else str(v) for v in row] for row in sheet.iter_rows(values_only=True)]


def read_table(name, first_column):
    """Return the rows of data/<name>.xlsx or data/<name>.csv as dicts.

    Rows above the header (the header is the row whose first cell is
    `first_column`) and empty rows are skipped.
    """
    xlsx, csv_path = DATA_DIR / f"{name}.xlsx", DATA_DIR / f"{name}.csv"
    if xlsx.exists():
        rows = _rows_from_xlsx(xlsx)
    elif csv_path.exists():
        rows = _rows_from_csv(csv_path)
    else:
        return []

    header_at = next((i for i, r in enumerate(rows) if r and r[0].strip() == first_column), None)
    if header_at is None:
        log.warning("%s: no header row starting with %r", name, first_column)
        return []
    header = [h.strip() for h in rows[header_at]]
    table = []
    for r in rows[header_at + 1:]:
        if not any(cell.strip() for cell in r):
            continue
        r = list(r) + [""] * (len(header) - len(r))
        table.append({h: r[i].strip() for i, h in enumerate(header) if h})
    return table


def _split(value):
    return [v.strip() for v in value.split(";") if v.strip()]


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------

def load_students():
    """Student profiles from the data file, with lists already split."""
    students = []
    for row in read_table("students", "id"):
        try:
            students.append({
                "id": int(row["id"]),
                "first_name": row["first_name"],
                "year": int(row["year"]),
                "field": row["field"],
                "can_help": _split(row["can_help"]),
                "need_help": _split(row["need_help"]),
                "availability": _split(row["availability"]),
                "languages": _split(row["languages"]),
                "study_style": row["study_style"],
                "session_length": int(row["session_length"]),
            })
        except (KeyError, ValueError) as e:
            log.warning("Skipping student row %s: %s", row.get("id", "?"), e)
    return students


def students_by_id():
    return {s["id"]: s for s in load_students()}


def public_profile(student):
    """The only personal data other students may see (specification rule)."""
    return {
        "id": student["id"],
        "first_name": student["first_name"],
        "year": student["year"],
        "field": student["field"],
    }


def load_practice():
    """Ready-made practice: subject -> {"idea", "tasks": [{"title", "task", "hint"}]}."""
    return json.loads((DATA_DIR / "practice.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Session requests
# ---------------------------------------------------------------------------

# Keyboard-mash test requests of our own ("Futkfufk", "Hhhhjjh"). They stay in the
# Google Sheet, but the app does not bring them back from it. New ids continue after R041.
TEST_REQUESTS = {"R039", "R040"}


def load_requests():
    return read_table("session_requests", "request_id")


def partner_history():
    """Past requests per partner id: how many were confirmed, declined, pending."""
    stats = {}
    for r in load_requests():
        try:
            pid = int(r.get("partner_id", ""))
        except ValueError:
            continue
        s = stats.setdefault(pid, {"confirmed": 0, "declined": 0, "pending": 0, "total": 0})
        status = r.get("status", "").lower()
        if status == "confirmed":
            s["confirmed"] += 1
        elif status.startswith("declined"):
            s["declined"] += 1
        else:
            s["pending"] += 1
        s["total"] += 1
    return stats


def _next_request_id(rows):
    numbers = [int(r["request_id"][1:]) for r in rows
               if r.get("request_id", "").startswith("R") and r["request_id"][1:].isdigit()]
    return f"R{(max(numbers) if numbers else 0) + 1:03d}"


def _write_requests(rows):
    """Write all requests to the CSV (also when the history came from an .xlsx file)."""
    path = DATA_DIR / "session_requests.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=REQUEST_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({c: r.get(c, "") for c in REQUEST_COLUMNS})


def save_request(record):
    """Give the request the next id + a timestamp and append it to the CSV."""
    with _write_lock:
        rows = load_requests()
        record = dict(record)
        record["request_id"] = _next_request_id(rows)
        record["timestamp"] = now().strftime("%Y-%m-%d %H:%M")
        rows.append({k: str(v) for k, v in record.items()})
        _write_requests(rows)
    return record


def add_missing_requests(sheet_rows):
    """Add requests from the Google Sheet that the CSV does not have yet.

    Used after a server restart: the CSV is then back to the GitHub version,
    but the sheet (filled by Make) has every request. Existing rows are never
    changed. Returns the ids that were added.
    """
    with _write_lock:
        rows = load_requests()
        known = {r.get("request_id") for r in rows}
        added = []
        for r in sheet_rows:
            rid = r.get("request_id", "")
            if re.fullmatch(r"R\d+", rid) and rid not in known and rid not in TEST_REQUESTS:
                rows.append({c: r.get(c, "") for c in REQUEST_COLUMNS})
                known.add(rid)
                added.append(rid)
        if added:
            rows.sort(key=lambda r: int(r["request_id"][1:]) if re.fullmatch(r"R\d+", r.get("request_id", "")) else 0)
            _write_requests(rows)
    return added


# ---------------------------------------------------------------------------
# Data checks (project step "Check the results")
# ---------------------------------------------------------------------------

def data_checks():
    """Look for problems in the data files. Returns a list of (level, message)."""
    findings = []
    students = load_students()
    by_id = {s["id"]: s for s in students}

    findings.append(("info", f"{len(students)} student profiles loaded from data/students."))
    allowed = {
        "can_help": set(SUBJECTS), "need_help": set(SUBJECTS),
        "availability": set(TIMES), "languages": set(LANGUAGES),
    }
    for s in students:
        for col, ok in allowed.items():
            bad = [v for v in s[col] if v not in ok]
            if bad:
                findings.append(("warn", f"Student {s['id']} ({s['first_name']}): unknown {col} {bad}."))
        if s["study_style"] not in STUDY_STYLES:
            findings.append(("warn", f"Student {s['id']}: unknown study style '{s['study_style']}'."))
        if not s["can_help"]:
            findings.append(("warn", f"Student {s['id']} ({s['first_name']}) cannot help with any subject."))

    practice = load_practice()
    no_helper = [x for x in SUBJECTS if not any(x in s["can_help"] for s in students)]
    no_tasks = [x for x in SUBJECTS if len(practice.get(x, {}).get("tasks", [])) != 3]
    if no_helper:
        findings.append(("warn", f"No student can help with: {', '.join(no_helper)}."))
    if no_tasks:
        findings.append(("warn", f"No ready-made practice tasks for: {', '.join(no_tasks)}."))
    if not no_helper and not no_tasks:
        findings.append(("info", f"All {len(SUBJECTS)} subjects have a student who can help "
                                 "and ready-made practice tasks."))

    requests = load_requests()
    findings.append(("info", f"{len(requests)} session requests in data/session_requests."))

    people = {}
    for r in requests:
        rid = r.get("request_id", "?")
        try:
            pid = int(r.get("partner_id", ""))
        except ValueError:
            findings.append(("warn", f"{rid}: partner_id is not a number."))
            continue
        partner = by_id.get(pid)
        if partner is None:
            findings.append(("warn", f"{rid}: partner_id {pid} is not in the student list."))
        else:
            if partner["first_name"] != r.get("partner_first_name"):
                findings.append(("warn", f"{rid}: partner {pid} is {partner['first_name']} in students, "
                                         f"but '{r.get('partner_first_name')}' in the request."))
            if r.get("subject") not in partner["can_help"]:
                findings.append(("warn", f"{rid}: {partner['first_name']} is asked for "
                                         f"{r.get('subject')}, which is not in their 'can help with'."))
        try:
            score = int(r.get("match_score", ""))
            if not 0 <= score <= 100:
                findings.append(("warn", f"{rid}: match_score {score} is outside 0-100."))
        except ValueError:
            findings.append(("warn", f"{rid}: match_score is not a number."))
        if r.get("status", "") not in REQUEST_STATUSES:
            findings.append(("warn", f"{rid}: unknown status '{r.get('status')}'."))
        name = r.get("requester_first_name", "")
        people.setdefault(name, set()).add((r.get("requester_year"), r.get("requester_field")))

    for name, combos in sorted(people.items()):
        if len(combos) > 1:
            shown = "; ".join(f"year {y}, {f}" for y, f in sorted(combos))
            findings.append((
                "warn",
                f"'{name}' appears with {len(combos)} different year/field combinations ({shown}). "
                "Either these are different students with the same first name, or the generated data "
                "is inconsistent. A student id column would make this clear.",
            ))
    return findings
