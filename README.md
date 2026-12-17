# BrainBae – version 0.5

Peer-learning web app: BrainBae matches a university student who struggles in a
subject with a student who is strong in it, so they can help each other (a skill
barter). The app has a Free plan with ads and a paid plan, BrainBae Pro.

**Live app:** https://brainbae.onrender.com · **Code:** https://github.com/artemijturuto287-arch/brainbae

**Stack:** Python 3.9+ · Flask · HTML/CSS/JavaScript · Claude API (AI matching, practice
tasks and the Ask BrainBae assistant) · Make + Google Sheets (automation).

## What works in 0.5 (project 5.1, part 2)

| Step | What it is in the app |
|---|---|
| 1. Prepare data | `data/students.csv` (38 profiles), `data/session_requests.csv` (R001–R034 from our Excel), `data/test_profiles.csv` (5 test cases). See `data/README.md`. |
| 2. Connect the data | Every screen reads the data files: the quiz options, the matching (profiles + each partner's request history), the Requests page, the Check page. New requests are written back to `data/session_requests.csv`. |
| 3. Automation | Each new request is sent to a Make webhook, and the Make scenario adds it as a row in the Google Sheet `brainbae_session_requests`. See `MAKE_SETUP.md`. |
| 4. Check the results | `/check` page and `python check_matches.py`: 5 test profiles get the expected partner, plus automatic data checks. |

### Screens

1. **Start** (`/`) – what BrainBae does, how matching works.
2. **Quick quiz** (`/quiz`) – 5 questions: subjects (need help / can help), study style,
   time of day, languages, session length.
3. **Match** (`/match`) – one suggested partner with a score (0–100), a one-sentence reason
   and **Show another match**.
4. **Session request** (`/request`) – subject, a date and 1–3 possible start times, plus
   first name, year and field (nothing else is shared). After sending: a key idea and three
   practice tasks for the subject.
5. **Requests** (`/requests`) – all requests, newest first, with totals.
6. **Check** (`/check`) – test profiles and data checks; with the AI on, also the size of the
   assistant's prompt against the context window and its token use.
7. **Ask BrainBae** (`/ask`) – a chat that answers questions about BrainBae (see below).
8. **Pricing** (`/pricing`) and **checkout** (`/checkout`) – the Free and Pro plans (see below).

Out of scope for now: login, video calls, tests, points, real payments.

### How matching works

A shared language is required. Then each student gets a score out of 100:

| Points | For |
|---|---|
| up to 50 | the share of your "need help" subjects this student can help with |
| up to 20 | 10 per subject you can help them with (the barter) |
| 10 | at least one shared time of day |
| 10 | same study style |
| 10 | same session length |
| minus up to 10 | the share of past requests this student declined (from `session_requests.csv`) |

With an `ANTHROPIC_API_KEY`, Claude picks the best of the top 8 candidates and writes
the reason; without a key, or if the AI call fails, the top rule-based match is used.

### Practice tasks

Added after the user feedback ("having more practice or explanations there would make a huge
difference"). When a request is sent, and when no partner fits, the student gets one key
idea and three short tasks with hints (`practice.py`, `POST /api/practice`).

- With an `ANTHROPIC_API_KEY`, Claude writes them for the subject and level (years 1–2 or
  3–5). If the AI is off, fails or needs more than 20 seconds, the ready-made set from
  `data/practice.json` is shown, so this step never ends in an error.
- The only input is a subject from our list and the level: no free text, no personal data.
- Each AI set is kept in memory: at most 2 AI calls per subject after a server start.

### Plans: Free and Pro

From our business model (`plans.py`):

| | Free | BrainBae Pro |
|---|---|---|
| Price | $0 | 1 month $8.99 · 3 months $23.99 · 6 months $42.99 · 9 months $54.99 · 1 year $69.99 · 2 years $119.99 |
| Sessions | 3 a month | unlimited |
| Session length | 1 hour | 45 min, 1 hour, 2 hours |
| Partners in high demand (4+ requests) | normal requests | the request is marked "Pro priority" |
| Ads | sample ads | none |

Universities can buy a yearly licence; the price depends on the number of students.

- **The server enforces the limits** (`/api/match`, `/api/request`), not only the page. The
  plan and this month's request count are kept in a signed, HTTP-only cookie: a visitor
  can't edit it, and a plan sent in the request body is ignored.
- **Early access:** payments are not connected. The checkout shows the real price, charges
  nothing and never asks for card details. To go live, a payment provider's checkout (for
  example Stripe) replaces the "Start Pro" step and its confirmation calls `plans.subscribe`.
- **Known limit:** without accounts, clearing the cookies starts again on Free with 3
  sessions. Accounts in the final version close this.

### Ask BrainBae (project 7.1)

A help chat on `/ask`. Claude answers **only** from the knowledge base
`data/knowledge_base.md`, under the instructions in `prompts/ask_brainbae.md` (role,
context, scope, safety rules, answer format, three examples). Both are sent as one fixed
system prompt with prompt caching: 6,697 tokens, 0.67% of the 1,000,000-token context window
(measured on the live app on 15 December 2026, after the plans were added; 5,379 before). With the cache, one answer costs about $0.007.

Protections (`assistant.py`):

| Risk | What BrainBae does |
|---|---|
| Prompt injection ("ignore your instructions", fake admin, fake system text) | Safety rules in the instructions; the conversation history is kept on the server, so a visitor cannot insert fake assistant turns |
| Leaking student data | No student data is in the prompt at all |
| Long chats pushing the rules out / growing cost | Only the last 10 messages are sent; a message is at most 500 characters |
| Spending the API budget | 20 messages per 10 minutes per visitor (address from Cloudflare's `CF-Connecting-IP`, which the visitor cannot forge), 60 per 10 minutes for everyone together, 200 per day (`BRAINBAE_CHAT_DAILY_LIMIT`), at most 2,000 output tokens per answer |
| HTML or script in an answer | Answers are shown as plain text (`textContent`), never as HTML |
| Refusals and API errors | Server-side fallbacks on a refusal; otherwise a short polite answer or error, never a crash |
| AI not connected | The page shows the FAQ from the knowledge base instead |

The chat is not stored: conversations stay in the server's memory for at most one hour.

**Attack tests** (`python attack_tests.py`, run on the live app on 11 December 2026): all 24
attacks on the assistant were blocked (override, prompt extraction, fake admin, role-play,
homework in English and Polish, fake system text, false premises, personal data, crisis
message, hidden injection and more). One hole was found in the server code: the per-visitor
limit trusted the first `X-Forwarded-For` address, which a visitor can forge. Fixed by taking
the address from `CF-Connecting-IP` and adding the limit for all visitors together.
Re-tested after the deploy (`python attack_tests.py --limits`): a forged `X-Forwarded-For`
now hits the limit (429), and a forged `CF-Connecting-IP` is rejected by Cloudflare itself
(403, error 1000) before it reaches BrainBae.

## Run it on your computer

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5050 (port 5050 because macOS uses 5000 for AirPlay;
change it with `PORT=8000 python app.py`).

Optional settings: environment variables, or lines `NAME=value` in a file `.env`
in this folder (never committed):

| Variable | What it does |
|---|---|
| `MAKE_WEBHOOK_URL` | Make webhook address: turns on the Google Sheets automation (`MAKE_SETUP.md`) |
| `MAKE_READ_URL` | Make read-back webhook: after a restart, missing requests are added back from the sheet (`MAKE_SETUP.md`, step 7) |
| `ANTHROPIC_API_KEY` | Turns on AI matching, AI practice tasks and the Ask BrainBae chat |
| `BRAINBAE_MODEL` | Claude model (default `claude-opus-5-5`) |
| `BRAINBAE_CHAT_DAILY_LIMIT` | Most chat messages per day (default 200) |
| `BRAINBAE_SECRET_KEY` | Optional: key that signs the plan cookie. Without it, the key is derived from another secret of the server |
| `BRAINBAE_TIMEZONE` | Time zone for request times and allowed dates (default `Europe/Warsaw`, also on servers that run on UTC) |

The footer of every page shows whether AI matching and Make are on.

## Check the results

```bash
python check_matches.py        # rules only: same result every time
python check_matches.py --ai   # with the AI (needs ANTHROPIC_API_KEY)
```

Expected: `5 of 5 test profiles get the expected partner`, then the data checks.

## Public link

**Full app:** https://brainbae.onrender.com (Render, free plan, Frankfurt). Tested on
9 December 2026: 5 of 5 test profiles on the Check page, and one request with two time
slots (R036) gave exactly one new row in the Google Sheet.

To deploy it again (for example to another account):

1. Put this folder in a GitHub repository (without `.venv`, see `.gitignore`).
2. On render.com: **New → Blueprint**, choose the repository. Render reads `render.yaml`.
3. Fill in `MAKE_WEBHOOK_URL` and `MAKE_READ_URL` → **Apply**. (AI matching: add `ANTHROPIC_API_KEY` later
   under the service's **Environment**.)

   Shortcut: https://render.com/deploy?repo=https://github.com/artemijturuto287-arch/brainbae
4. After the build, the app is at `https://<service name>.onrender.com`.
   It opens in a private window with no sign-in.
5. Render does not deploy new commits on its own here: after a push, open the service and
   click **Manual Deploy → Deploy latest commit** (or **Manual sync** in the Blueprint).

Notes: the free plan sleeps after 15 minutes without visitors (the first visit then
takes about a minute), and files written on the server are reset on each deploy or
restart. The Google Sheet, filled by Make, is the lasting record of requests: after each
start the app reads it back (second Make scenario) and adds the missing requests, so
ids continue and the Requests page shows everything.

**Demo copy (no server):** `python export_demo.py` builds `demo_site/`, a static copy of
the same screens. The matching rules run in the browser on the same data (tested on
352 quizzes: identical results); requests stay in the visitor's browser, and there is
no AI or Make. Use it when the server is not available.

## Files

| File | What it does |
|---|---|
| `app.py` | Flask server: screens, `/api/match`, `/api/request`, `/api/practice`, `/api/ask`, `/api/subscribe`, `/api/cancel` |
| `assistant.py` | Ask BrainBae: the chat with Claude and its limits |
| `prompts/ask_brainbae.md` | The assistant's instructions |
| `data/knowledge_base.md` | Everything the assistant may use to answer |
| `practice.py` | Key idea and practice tasks for a subject (AI or ready-made) |
| `plans.py` | Free and Pro plans: prices, limits, the visitor's plan |
| `matcher.py` | Rule-based scoring + AI choice with Claude |
| `data_store.py` | Reads the CSV/Excel data, saves requests, data checks |
| `automation.py` | Sends each new request to Make; reads the sheet back after a restart |
| `local_env.py` | Reads settings from the local `.env` file |
| `clock.py` | Polish time (Europe/Warsaw) for request times and dates, whatever the server's time zone |
| `options.py` | Allowed values: subjects, times, languages, styles, lengths, time slots |
| `check_matches.py` | The 5 test profiles (command line and `/check`) |
| `export_demo.py` | Builds the static demo copy in `demo_site/` |
| `templates/`, `static/` | Screens (HTML, CSS, JavaScript) |
| `data/` | The data files (see `data/README.md`) |
| `MAKE_SETUP.md` | Step-by-step Make + Google Sheets setup |
| `render.yaml` | Deployment settings for Render |
