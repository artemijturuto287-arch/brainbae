"""Automation step: send every new session request to a Make scenario.

Make scenario 1, "session requests to Google Sheets" (see MAKE_SETUP.md):
  1. Webhooks > Custom webhook      (receives the JSON below)
  2. Google Sheets > Add a row      (writes it to "brainbae_session_requests")

Make scenario 2, "read requests from Google Sheets" (optional):
  Webhooks > Custom webhook -> Google Sheets > Make an API call (all rows)
  -> JSON > Transform to JSON -> Webhooks > Webhook response
  The app calls it once after each start, so that requests survive a restart
  of the free server (its files are reset to the GitHub version).

Webhook addresses: environment variables MAKE_WEBHOOK_URL and MAKE_READ_URL.
Without them the requests are still saved in data/session_requests.csv.
"""

import json
import logging
import os
import urllib.error
import urllib.request

log = logging.getLogger("brainbae.automation")


APP_VERSION = "0.5"


def make_webhook_url():
    return os.environ.get("MAKE_WEBHOOK_URL", "").strip()


def make_read_url():
    return os.environ.get("MAKE_READ_URL", "").strip()


def _allowed(url):
    return url.startswith(("https://", "http://127.0.0.1", "http://localhost"))


def send_to_make(record):
    """POST the request to Make. Returns "sent", "not_configured" or "failed"."""
    url = make_webhook_url()
    if not url:
        return "not_configured"
    if not _allowed(url):
        log.warning("MAKE_WEBHOOK_URL must start with https://")
        return "failed"

    body = json.dumps({**record, "app_version": APP_VERSION}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            ok = 200 <= resp.status < 300
    except (urllib.error.URLError, TimeoutError) as e:
        log.warning("Could not send request %s to Make: %s", record.get("request_id"), e)
        return "failed"
    if not ok:
        log.warning("Make answered %s for request %s", resp.status, record.get("request_id"))
    return "sent" if ok else "failed"


def fetch_sheet_requests(timeout=20):
    """All rows of the Google Sheet, via the Make read scenario.

    Returns a list of dicts (sheet header -> cell text), or None when
    MAKE_READ_URL is not set or the answer is not usable.
    """
    url = make_read_url()
    if not url:
        return None
    if not _allowed(url):
        log.warning("MAKE_READ_URL must start with https://")
        return None

    body = json.dumps({"action": "list_requests", "app_version": APP_VERSION}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        log.warning("Could not read the requests from the Google Sheet: %s", e)
        return None

    # Google Sheets API answer: {"range": ..., "values": [[header...], [row...], ...]}
    values = data.get("values") if isinstance(data, dict) else None
    if not isinstance(values, list) or not values or not isinstance(values[0], list):
        log.warning("The Make read scenario did not return sheet rows")
        return None
    header = [str(h).strip() for h in values[0]]
    if "request_id" not in header:
        log.warning("The sheet has no request_id column")
        return None

    rows = []
    for cells in values[1:]:
        if not isinstance(cells, list):
            continue
        # The API leaves out empty cells at the end of a row.
        cells = [str(c).strip() for c in cells] + [""] * (len(header) - len(cells))
        row = {h: cells[i] for i, h in enumerate(header) if h}
        if row.get("request_id"):
            rows.append(row)
    return rows
