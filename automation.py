"""Automation step: send every new session request to a Make scenario.

The Make scenario (see MAKE_SETUP.md) has two modules:
  1. Webhooks > Custom webhook      (receives the JSON below)
  2. Google Sheets > Add a row      (writes it to "brainbae_session_requests")

Set the webhook address in the environment variable MAKE_WEBHOOK_URL.
Without it the request is still saved in data/session_requests.csv.
"""

import json
import logging
import os
import urllib.error
import urllib.request

log = logging.getLogger("brainbae.automation")


def make_webhook_url():
    return os.environ.get("MAKE_WEBHOOK_URL", "").strip()


def send_to_make(record):
    """POST the request to Make. Returns "sent", "not_configured" or "failed"."""
    url = make_webhook_url()
    if not url:
        return "not_configured"
    local_test = url.startswith(("http://127.0.0.1", "http://localhost"))
    if not (url.startswith("https://") or local_test):
        log.warning("MAKE_WEBHOOK_URL must start with https://")
        return "failed"

    body = json.dumps({**record, "app_version": "0.5"}).encode("utf-8")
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
