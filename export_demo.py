"""Build a static demo copy of BrainBae: the same screens, no server needed.

    python export_demo.py        ->  demo_site/  (open demo_site/index.html)

Every page is rendered by the Flask app in "demo mode". The server
endpoints are replaced by static/demo-api.js, which runs the same matching and
plan rules on the sample data written to static/demo-data.js. The demo cannot call
the AI or Make: requests sent from it stay in the visitor's browser.
The full app (python app.py, or the Render deployment) does both.
"""

import json
import re
import shutil
from pathlib import Path

import plans
from app import MAX_DAYS_AHEAD, app
from data_store import load_practice, load_requests, load_students, partner_history
from matcher import IN_DEMAND_REQUESTS
from options import FIELDS, TIME_SLOTS, YEARS

ROOT = Path(__file__).parent
OUT = ROOT / "demo_site"

PAGES = {
    "/": "index.html",
    "/quiz": "quiz.html",
    "/match": "match.html",
    "/request": "request.html",
    "/requests": "requests.html",
    "/check": "check.html",
    "/ask": "ask.html",
    "/pricing": "pricing.html",
    "/checkout": "checkout.html",
}

# Client scripts that redirect between screens.
REDIRECTS = {'"/quiz"': '"quiz.html"', '"/match"': '"match.html"'}


def local_link(url):
    """'/quiz' -> 'quiz.html', '/#how' -> 'index.html#how', '/static/x' -> 'static/x'."""
    path, hash_mark, anchor = url.partition("#")
    if path.startswith("/static/"):
        path = path[1:]
    elif path in PAGES:
        path = PAGES[path]
    return path + hash_mark + anchor


def rewrite_html(html):
    return re.sub(r'(href|src)="(/[^"]*)"',
                  lambda m: f'{m.group(1)}="{local_link(m.group(2))}"', html)


def next_request_number():
    numbers = [int(r["request_id"][1:]) for r in load_requests()
               if r.get("request_id", "").startswith("R") and r["request_id"][1:].isdigit()]
    return (max(numbers) if numbers else 0) + 1


def demo_data():
    return {
        "students": load_students(),
        "practice": load_practice(),
        "history": partner_history(),
        "nextRequestNumber": next_request_number(),
        "timeSlots": TIME_SLOTS,
        "years": YEARS,
        "fields": FIELDS,
        "maxDaysAhead": MAX_DAYS_AHEAD,
        "inDemandRequests": IN_DEMAND_REQUESTS,
        "terms": plans.TERMS,
        "freeSessions": plans.FREE_SESSIONS_PER_MONTH,
        "freeLengths": plans.FREE_LENGTHS,
        "allLengths": plans.ALL_LENGTHS,
    }


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "static").mkdir(parents=True)

    for f in (ROOT / "static").iterdir():
        text = f.read_text(encoding="utf-8")
        if f.suffix == ".js":
            for old, new in REDIRECTS.items():
                text = text.replace(old, new)
        (OUT / "static" / f.name).write_text(text, encoding="utf-8")

    (OUT / "static" / "demo-data.js").write_text(
        "// Sample data for the demo copy (made by export_demo.py).\n"
        "window.BB_DATA = " + json.dumps(demo_data(), ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8")

    app.config["DEMO_MODE"] = True
    client = app.test_client()
    for route, filename in PAGES.items():
        response = client.get(route)
        if response.status_code != 200:
            raise SystemExit(f"{route} answered {response.status_code}")
        (OUT / filename).write_text(rewrite_html(response.get_data(as_text=True)), encoding="utf-8")

    leftovers = [f"{p.name}: {m}" for p in OUT.glob("*.html")
                 for m in re.findall(r'(?:href|src)="/[^"]*"', p.read_text(encoding="utf-8"))]
    if leftovers:
        raise SystemExit("Links still pointing at the server:\n" + "\n".join(leftovers))
    print(f"Demo written to {OUT} ({len(PAGES)} pages)")


if __name__ == "__main__":
    build()
