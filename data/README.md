# BrainBae data (version 0.5)

All data is sample data: no real students. Lists inside one cell are separated by `;`.
Each file may be replaced by an Excel file with the same name (`students.xlsx`,
`session_requests.xlsx`); a title row above the header is skipped.

## students.csv – 38 profiles

`id, first_name, year, field, can_help, need_help, availability, languages, study_style, session_length`

| ids | Who | Where they come from |
|---|---|---|
| 1–8 | Maya, Jonas, Aisha, Tomasz, Lena, Kofi, Sofia, Ravi | The partners in our Excel "brainbae_session_requests". Their `can_help` covers every subject they were asked for there. |
| 9–24 | Sara, Nina, Julia, Emma, Leon, Ben, Zuzanna, Ola, Marta, Lukas, Iga, Hannah, Chloe, Wiktor, Oskar, Mateo | The requesters in the same Excel, with the year and field of their profile. |
| 25–30 | Zofia, Oliver, Daniel, Mei, Anna, Yusuf | Extra profiles to reach about 30 students (our v0.5 goal) and to cover Ukrainian, the one quiz language nobody from the Excel speaks. |
| 31–38 | Camille, Theo, Filip, Priya, Nadia, Samuel, Elif, Marco | Added on 17 December 2026 after the user feedback: more partners for programming (5 → 9 for Python, plus the new subject Web Development) and the new subject French, with partners who need Mathematics back. |

The Excel has only names, year, field and subjects. We filled in availability,
languages, study style and session length (the quiz questions) ourselves.

## session_requests.csv – request history + new requests

The first 11 columns are the columns of our Excel; R001–R034 were copied from it.

- `timestamp`: only the date was copied (the time of day was cut off in our copy).
- `session_date`, `time_slot_1–3`, `session_length`, `language`, `matched_by`: new in 0.5,
  filled for requests sent from the app, empty for the history.
- `priority`: `pro` when the request was sent with BrainBae Pro, otherwise empty.
- The `status` of past requests is used in matching: partners who declined many
  requests lose up to 10 points.

### Data cleaning: repeated first names (done 9 December 2026)

In the AI-generated Excel, 8 first names appeared with different years or fields
(for example "Ben" in year 2 Economics, year 1 Management and year 3 Finance). The
data checks on the `/check` page found this. We read them as different students with
the same first name: the rows that match the student's profile in `students.csv` keep
the name, and every other student got a first name of their own.

| Request(s) | Year, field | Was | Now |
|---|---|---|---|
| R011 | 1, Management | Ben | Adam |
| R024 | 3, Finance | Ben | Felix |
| R004 | 3, Economics | Emma | Clara |
| R027 | 2, Law | Emma | Ines |
| R034 | 3, Law | Emma | Laura |
| R021, R032 | 1, Management | Julia | Kasia |
| R018 | 2, Data Science | Leon | Noah |
| R016, R028 | 2, Management | Lukas | Piotr |
| R022 | 1, Data Science | Lukas | Elias |
| R029 | 3, Accounting | Marta | Natalia |
| R010 | 3, Computer Science | Ola | Igor |
| R031 | 3, Finance | Ola | Weronika |
| R033 | 2, Accounting | Ola | Amira |
| R023 | 2, Data Science | Zuzanna | Hugo |

The same names were changed in the Google Sheet. Nothing else in these rows changed.
Now every first name stands for one student; the data checks show no warning.

### Test requests left out

R039 and R040 were our own tests with keyboard-mash names. They are still rows in the Google
Sheet, but the app skips them when it reads the sheet back (`TEST_REQUESTS` in
`data_store.py`).

## practice.json – ready-made practice tasks

One set per quiz subject: a key idea and three tasks with a hint. Shown when the AI is off or
does not answer, and in the demo copy. The Check page warns if a subject has no set.

## test_profiles.csv – 5 test cases

Quiz answers with the partner we expect (T1 → Maya, T2 → Ravi, T3 → Kofi,
T4 → Lena, T5 → Sofia). Used by `check_matches.py` and the `/check` page.
