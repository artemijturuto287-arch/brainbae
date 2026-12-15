# Automation step: Make → Google Sheets

**Goal (project 5.1, part 2, step 3):** every session request sent from BrainBae
becomes exactly one new row in the Google Sheet `brainbae_session_requests`.

```
BrainBae (POST /api/request)
   ├─ saves the request in data/session_requests.csv
   └─ sends the same request as JSON to the Make webhook
         └─ Make scenario: Webhooks › Custom webhook → Google Sheets › Add a row
```

The Google Sheet is already in the team's Drive folder *BrainBae – Project Step 3*,
with the header row and our 34 sample requests (R001–R034).
Time needed: about 15 minutes. You need a free Make account (make.com).

## 1. Create the webhook

1. In Make, click **Create a new scenario**.
2. Click the big **+**, search for **Webhooks** and choose **Custom webhook**.
3. Click **Add**, name it `BrainBae session requests`, click **Save**.
4. Click **Copy address to clipboard**. The address looks like
   `https://hook.eu2.make.com/abc123…`. Keep it private: anyone who has it can add rows.

## 2. Give the address to BrainBae

On your computer: create a file `.env` in the `brainbae` folder with one line
(the file is in `.gitignore`, so the address never goes to GitHub):

```
MAKE_WEBHOOK_URL=https://hook.eu2.make.com/abc123…
```

Then restart the app (`python app.py`).

On Render: open the service → **Environment** → add `MAKE_WEBHOOK_URL` → **Save**
(Render restarts the app).

The footer of every page now says **Make → Google Sheets: connected**.

## 3. Teach Make what a request looks like

1. In Make, click **Run once**. The webhook now waits for data.
2. In BrainBae, take the quiz and send one session request.
3. Make shows **Successfully determined**: it has learned the fields below.

No app at hand? Send the sample request from a terminal instead:

```bash
curl -X POST "$MAKE_WEBHOOK_URL" -H "Content-Type: application/json" -d '{
  "request_id": "R999", "timestamp": "2026-12-08 18:00",
  "requester_first_name": "Test", "requester_year": 2, "requester_field": "Finance",
  "partner_id": 4, "partner_first_name": "Tomasz", "subject": "Accounting",
  "match_score": 70, "matches_shown_before_accept": 2, "status": "pending",
  "session_date": "2026-12-09", "time_slot_1": "18:00", "time_slot_2": "19:30",
  "time_slot_3": "", "session_length": 60, "language": "English",
  "matched_by": "rules", "app_version": "0.5"}'
```

(Delete the R999 row from the sheet afterwards.)

## 4. Add the Google Sheets module

1. Click the small **+** to the right of the webhook → **Google Sheets** → **Add a row**.
2. **Connection:** sign in with Google. Make can only open sheets that this Google
   account can open: if the sheet is in another account's Drive, share the sheet
   with this account as **Editor** first.
3. **Search Method:** *Select from all*. **Spreadsheet ID:** the long id from the sheet's
   address (`docs.google.com/spreadsheets/d/<id>/edit`). **Sheet Name:** the first (only) tab.
4. **Table contains headers:** Yes. Make now lists one field per column.
5. Map each column to the webhook field with the same name. Quickest way: click the
   column's box and type `{{1.request_id}}` (and so on); Make turns it into a field.

| Column | Webhook field |
|---|---|
| A request_id | `request_id` |
| B timestamp | `timestamp` |
| C requester_first_name | `requester_first_name` |
| D requester_year | `requester_year` |
| E requester_field | `requester_field` |
| F partner_id | `partner_id` |
| G partner_first_name | `partner_first_name` |
| H subject | `subject` |
| I match_score | `match_score` |
| J matches_shown_before_accept | `matches_shown_before_accept` |
| K status | `status` |
| L session_date | `session_date` |
| M time_slot_1 | `time_slot_1` |
| N time_slot_2 | `time_slot_2` |
| O time_slot_3 | `time_slot_3` |
| P session_length | `session_length` |
| Q language | `language` |
| R matched_by | `matched_by` |
| S priority (optional) | `priority` (`pro` for a Pro request, otherwise empty) |

6. Click **OK**, then **Save** (bottom left).

## 5. Switch it on

1. Turn on the scenario (the switch at the bottom left).
2. Under **Scheduling**, choose **Immediately as data arrives**.

## 6. Check the result (our verification step)

1. In BrainBae, send **one** request with **two** time slots.
2. The confirmation says *"…sent to our Make scenario, which adds it as a new row in Google Sheets."*
3. In the sheet, check that **exactly one** new row appeared with the right
   `requester_first_name`, `partner_first_name`, `subject`, `session_date`,
   `time_slot_1` and `time_slot_2`, and that `time_slot_3` is empty.
4. In Make, open **History**: the run should be green with 1 operation per module.

## 7. Second scenario: read the requests back after a restart

The free Render server resets its files to the GitHub version when it restarts
(after 15 minutes without visitors, or after a deploy). The Google Sheet keeps every
request, so BrainBae asks the sheet for them once after each start and adds back the
missing ones. Without this, request ids would start again (a second R037) and the
Requests page would forget the new requests.

Scenario **BrainBae – read requests from Google Sheets**, 4 modules in a row:

| # | Module | Settings |
|---|---|---|
| 1 | Webhooks › Custom webhook | New webhook `BrainBae read requests` |
| 2 | Google Sheets › Make an API Call | Same Google connection; URL `spreadsheets/<spreadsheet id>/values/A1:R2000` (`A1:S2000` with the priority column); Method `GET` |
| 3 | JSON › Transform to JSON | Object: `{{2.body}}` |
| 4 | Webhooks › Webhook response | Status `200`; Body: `{{3.json}}` |

Switch it on (*Immediately as data arrives*) and give its address to BrainBae as
`MAKE_READ_URL` (in `.env` locally, under **Environment** on Render).

Test from a terminal: it answers with all rows of the sheet.

```bash
curl -X POST -H "Content-Type: application/json" -d '{"action":"list_requests"}' "$MAKE_READ_URL"
```

In BrainBae, the **Check** page shows when the sheet was read and which requests were
added back. Each read costs 4 Make credits (one per module), once per server start.

## If something goes wrong

| What you see | What to do |
|---|---|
| Footer says *not connected* | `MAKE_WEBHOOK_URL` is not set in the window or service that runs the app. |
| Confirmation says *Make did not answer* | Check the address (must start with `https://`) and your internet connection. The request is still saved in `data/session_requests.csv`. |
| `403 PERMISSION_DENIED` when choosing the sheet | The Google account connected in Make cannot open the sheet: share the sheet with that account (Editor). |
| No new row, but Make History shows a run | The Google Sheets module has an error: open the run to see it (often a column that was not mapped). |
| No run in Make History | The scenario is switched off. Make keeps the request in the webhook queue; switch it on and it will be processed. |
| Check page: *Could not read the Google Sheet yet* | The read scenario is off or `MAKE_READ_URL` is wrong. The app keeps working and tries again every 2 minutes. |
| Two rows for one request | The request was sent twice (double click). BrainBae disables the button while sending, so check Make History for a manual re-run. |

## Our setup (tested 9 December 2026)

- Scenario **BrainBae – session requests to Google Sheets**, active, runs immediately as data arrives.
- Test: one request with two time slots (Test → Maya, Accounting, 2026-12-10, 17:00 and 18:30)
  gave exactly one new row, R035, with all 18 columns filled correctly and `time_slot_3` empty.
  The same test from the live site gave R036.
- Scenario **BrainBae – read requests from Google Sheets**, active. Test: with R035 and R036
  removed from the app's file (as after a restart), the first page added both back from the
  sheet, and the next id was R037.

**Privacy:** the sheet holds first names, year and field of study only.
Share it with the team, not publicly.
