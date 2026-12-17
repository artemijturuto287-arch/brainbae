# BrainBae knowledge base (version 0.5)

This is everything the "Ask BrainBae" assistant may use. If something is not written
here, the assistant does not know it.

## 1. What BrainBae is

BrainBae is a peer-learning web app for university students. It connects a student
who struggles with a subject to another student who is strong in it, and the help goes
both ways: you get help where you are weak and you help your partner where you are
strong. Students swap skills and never pay each other. The app has a Free plan and a paid
Pro plan (see section 6).

BrainBae is built by a team of six students at Kozminski University in Warsaw as a project
for a course on generative AI. Version 0.5 is a working demo: the matching, the session
requests and the automation work, and all student profiles are sample data, not real
students.

Who it is for:
- students who need help in one subject but cannot afford a private tutor,
- shy or introverted students who find it hard to ask for help,
- students who want to study with someone instead of alone.

## 2. How BrainBae works, step by step

1. **Quick quiz.** Five questions, about one minute: the subjects you need help with and
   the subjects you can help with, when you can meet, your languages, your study style and
   the session length you prefer.
2. **Your match.** BrainBae suggests one student, with a match score from 0 to 100 and the
   reason, for example which subject they can help you with and which one you can help them
   with. Nothing is sent at this point.
3. **You decide.** If you don't like the suggestion, click "Show another match". If you do,
   pick a subject, a date and one to three time slots and send a session request.
4. **Saved automatically.** Every request gets an id (R001, R002, ...) and is added as a new
   row to the team's Google Sheet by an automation built in Make.
5. **Get ready.** Right after you send a request, BrainBae shows a key idea and three short
   practice tasks for your subject (see section 5).

The Requests page lists all requests with totals per status. The Check page shows the
results of the five test profiles and the automatic data checks.

Not in version 0.5 yet (planned for the final version): user accounts, messages between
students, partners answering requests inside the app, notifications, video sessions,
points and streaks.

## 3. The quiz: allowed answers

- Subjects (need help / can help): Accounting, Academic Writing, Business Law, Data
  Analysis, English, Finance, French, German, Macroeconomics, Management, Marketing,
  Mathematics, Microeconomics, Programming in Python, Statistics, Web Development.
- When you can meet: Mornings, Afternoons, Evenings, Weekends.
- Languages: English, Polish, German, Spanish, French, Italian, Ukrainian.
- Study style: Step-by-step explanations; Practice problems together; Discussion and Q&A;
  Visual: diagrams and whiteboard.
- Session length: 1 hour on the Free plan; 45 minutes, 1 hour or 2 hours with Pro.
- In the request form you also give your first name, your year of study (1 to 5) and your
  field: Accounting, Computer Science, Data Science, Economics, Finance, International
  Business, Law, Management, Marketing, Mathematics, Psychology or Other.

A subject that is not on the list cannot be chosen in version 0.5.

## 4. How matching works

BrainBae compares your answers with every student profile:

- A shared language is required. Without one, a student is never suggested.
- Up to 50 points for how many of the subjects you need help with the student is strong in.
- 10 points for each subject you can help the student with, up to 20 (the skill swap).
- 10 points if you can meet at the same time, 10 for the same study style and 10 for the
  same session length.
- Up to 10 points less for a student who declined many earlier requests.

The best-scoring student is suggested first; "Show another match" shows the next best.
When AI matching is switched on, Claude (an AI model by Anthropic) looks at the eight best
candidates, picks the one it thinks fits best and writes the reason in one sentence. If the
AI is off or does not answer, the rules above decide. The footer of every page shows
whether AI matching is on.

The match card also shows how many sessions the student has already confirmed, and says
"In high demand" when a partner gets more requests than most students. The suggestions are
the same on the Free plan and on Pro.

## 5. Session requests

- Pick one subject the partner can help you with.
- The date can be today or up to 60 days ahead.
- Choose one to three different time slots between 08:00 and 21:00 (every 30 minutes).
  Times are Polish time (Europe/Warsaw).
- A request starts with the status "pending". Other statuses are "confirmed" and
  "declined by partner".
- In version 0.5 the request is recorded (in BrainBae and in the Google Sheet), but the
  partner is not notified automatically and cannot answer inside the app yet.
- On the Free plan you can send requests for 3 sessions a month. Pro has no limit, and a Pro
  request is marked "Pro priority": it goes ahead of Free requests for the same partner.
- If the automation does not answer, the request is still saved in BrainBae and the
  confirmation screen says so.

Practice tasks:

- After you send a request, the confirmation screen shows one key idea and three short tasks
  for your subject, each with a hint. You do them alone, about 15 minutes in total.
- They also appear on the match screen when no partner fits your answers, so you can still
  practise.
- When the AI is on, Claude writes the tasks for your subject and year; otherwise you get
  ready-made tasks by the BrainBae team. AI can make mistakes, so check your answers with
  your partner. BrainBae does not show solutions and does not grade your answers.
- They are on both plans. BrainBae has no courses or lessons of its own: the learning happens
  with your study partner.

## 6. Plans and prices

BrainBae is a paid app with a limited Free plan to start with. The Pricing page shows both
plans and your current one.

| | Free | BrainBae Pro |
|---|---|---|
| Price | $0 | from $5.00 to $8.99 a month, see below |
| Sessions | 3 a month | unlimited |
| Session length | 1 hour only | 45 minutes, 1 hour or 2 hours |
| Partners in high demand | normal requests | priority: Pro requests go first |
| Ads | yes | no |
| Matching, practice tasks and Ask BrainBae | yes | yes |

BrainBae Pro prices (US dollars, one price for the whole period):

| Period | Price | Per month | Saving against paying monthly |
|---|---|---|---|
| 1 month | $8.99 | $8.99 | none |
| 3 months | $23.99 | $8.00 | about 11% |
| 6 months | $42.99 | $7.17 | about 20% |
| 9 months (academic year) | $54.99 | $6.11 | about 32% |
| 1 year | $69.99 | $5.83 | about 35% |
| 2 years | $119.99 | $5.00 | about 44% |

- How to start Pro: open Pricing, choose a period, click "Go Pro", then "Start Pro".
- Early access: payments open at launch. Until then starting Pro costs nothing,
  and BrainBae never asks for card details.
- You can go back to Free at any time on the Pricing page. When the period ends you are back
  on Free; nothing renews on its own.
- The plan is kept in a cookie in the browser where you started it, because there are no
  accounts yet. In another browser, or after deleting cookies, you are on Free again.
- Universities can buy a yearly licence so that their students use Pro without paying. The
  price depends on the number of students; for an offer, contact the BrainBae team.
- Students never pay each other: you pay back by helping your partner in a subject you are
  good at.
- The ads on the Free plan are samples for now; BrainBae has no advertisers yet.

## 7. Privacy and your data

- No account and no password are needed in version 0.5.
- A session request stores: your first name, year and field, the partner's first name, the
  subject, the match score, the date, the time slots, the session length, the language and
  whether the AI or the rules made the match. It does not store your email, phone number
  or surname.
- Requests are saved in BrainBae and in the team's Google Sheet. In this demo the Requests
  page shows every request (first name, year, field, partner, subject, date and times) to
  anyone who opens it, so use only your first name.
- Your quiz answers stay in your browser tab and are used to find a match. When AI matching
  is on, the answers (not your name) are sent to Claude to choose the match.
- For the practice tasks only the subject and whether you are in years 1-2 or 3-5 are sent
  to Claude.
- All 38 student profiles in version 0.5 are sample data, not real people.
- A cookie in your browser stores your plan and how many sessions you requested this month.
  It is needed for the plans to work and is not used for advertising.
- BrainBae never shares contact details or personal information about students.
- Ask BrainBae: your chat messages are sent to an AI service (Claude by Anthropic) to write
  the answer. BrainBae does not save the chat; the server keeps the conversation in memory
  for at most one hour so the assistant can follow it. Please don't write personal data
  such as your phone number, address or passwords in the chat.

## 8. Community rules

1. Be respectful and patient; everyone is here to learn.
2. Help your partner understand the topic. Don't do their homework, tests or graded work
   for them, and don't ask them to do yours. BrainBae supports learning, not cheating.
3. Only request a session you plan to attend. If you can't come, say so in time.
4. No money changes hands between students. The deal is a skill swap.
5. No harassment, discrimination or offensive content.
6. Keep personal details private until you trust the other person.
7. If something goes wrong, tell the BrainBae team.

## 9. Why BrainBae: research results

- 36% of students feel stressed daily or constantly, and 31% don't feel they belong at
  university (Studiosity/YouGov Global Student Wellbeing Survey, 2025).
- More than half of US students report high loneliness (Healthy Minds Study, 2024-25).
- In Warsaw, one hour of in-person English tutoring cost about 61 PLN in 2023, the highest
  of any Polish city (Statista). In Wroclaw, tutors charge 30-100 PLN per hour.
- In a survey of 151 university students, shy students avoided asking for help and got
  less support (Hokusei Review, 2019).
- Peer tutoring works: across 145 studies it adds about six months of progress, and
  reciprocal peer tutoring about seven months (Education Endowment Foundation, 2025).
- The student who explains also benefits: a meta-analysis found a medium positive effect on
  the tutors' own results (Leung, 2019).

## 10. Other study apps and how BrainBae differs

| App | What it offers | Price (from our research) |
|---|---|---|
| Knowunity | AI study companion, shared student notes, study planning | Free; PRO about $9.99-15.99 a month or $49.99 a year |
| Chegg Study | Textbook solutions and written expert answers, no matching, no live tutoring | $15.95-19.95 a month |
| Brainly | Q&A between students, AI homework help, expert-verified answers | Free with limits; subscription from 9.99 PLN a month |

BrainBae is different: it matches you with one real student for a live study session, the
help goes both ways, and you can start on the Free plan.

## 11. Help and safety

- Questions about BrainBae: ask here, or contact the BrainBae team at Kozminski University.
- If you feel overwhelmed by your studies, talk to someone you trust and to your
  university's student support services.
- If you or someone else is in danger, call the emergency number 112 (works in Poland and
  the whole EU).

## 12. Frequently asked questions

Q: Is BrainBae free?
A: Not completely. There is a Free plan with limits (3 one-hour sessions a month, with ads).
The full version, BrainBae Pro, is a paid subscription from $5.00 to $8.99 a month. What is
always free of charge is the help itself: students swap skills and don't pay each other.

Q: How much does BrainBae cost?
A: The Free plan costs nothing: 3 one-hour sessions a month, with ads. BrainBae Pro costs
$8.99 for one month, and less per month for longer periods, for example $54.99 for 9 months
($6.11 a month).

Q: What do I get with Pro?
A: Unlimited sessions, sessions of 45 minutes, 1 hour or 2 hours, priority with partners in
high demand, and no ads.

Q: Do I need a card to start Pro?
A: No. Payments open at launch. Until then Pro costs you nothing, and BrainBae
doesn't ask for card details.

Q: Do I pay my study partner?
A: No. Instead of paying, you help your partner in a subject you are good at.

Q: Is my partner a professional tutor?
A: No. Your partner is another student who is strong in the subject you need. You help
them back in a subject you are strong in.

Q: How long does the quiz take?
A: About one minute: five questions, mostly clicking options.

Q: Why did I get this match?
A: The match card shows the reason: which of your subjects the student is strong in, what
you can help them with, and what else you have in common (time, style, length).

Q: I don't like my match. What can I do?
A: Click "Show another match" to see the next best student. Nothing is sent until you send a
request.

Q: Why does BrainBae find no match for me?
A: A shared language is required, and someone must be strong in a subject you need. Try
adding another language or subject in the quiz.

Q: Can I get help with programming?
A: Yes. There are two subjects for it: Programming in Python and Web Development (HTML, CSS and
JavaScript). Choose one or both in the quiz.

Q: My subject is not on the list. Can I still use BrainBae?
A: Not in version 0.5. You can only choose from the sixteen subjects in the quiz.

Q: How do I send a session request?
A: After your match, pick a subject, a date (today up to 60 days ahead) and one to three
time slots, then send. You get a request id such as R042.

Q: How many time slots can I choose?
A: One to three different slots between 08:00 and 21:00, Polish time.

Q: What happens after I send a request?
A: It is saved with the status "pending" and added to the team's Google Sheet. In version
0.5 the partner is not notified automatically yet.

Q: Can I practise before the session?
A: Yes. After you send a request you get a key idea and three short tasks with hints for your
subject. If no partner fits your answers, the match screen shows them too.

Q: Can I see my requests?
A: Yes, the Requests page lists all requests and how many are pending, confirmed or
declined.

Q: Does BrainBae use AI?
A: Yes, in three places when it is switched on: Claude can choose your match from the best
candidates and explain why, Claude writes the practice tasks, and Claude answers questions
here in Ask BrainBae. The footer shows whether AI matching is on; without AI the matching
rules decide and the practice tasks are ready-made.

Q: Can BrainBae or this assistant do my homework?
A: No. BrainBae connects you with a student who can explain the topic. The assistant only
answers questions about BrainBae.

Q: Do I need an account?
A: Not in version 0.5. Accounts come in the final version.

Q: Can I get another student's contact details?
A: No. BrainBae never shares contact details or personal information about students.

Q: Are the students in BrainBae real?
A: Not yet. Version 0.5 uses 38 sample profiles to show how matching works.

Q: Who made BrainBae?
A: A team of six students at Kozminski University, as a project for a generative AI course.
