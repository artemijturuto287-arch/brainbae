# BrainBae data (version 0.5)

All data is sample data: no real students. Lists inside one cell are separated by `;`.
Each file may be replaced by an Excel file with the same name (`students.xlsx`,
`session_requests.xlsx`); a title row above the header is skipped.

## students.csv – 30 profiles

`id, first_name, year, field, can_help, need_help, availability, languages, study_style, session_length`

| ids | Who | Where they come from |
|---|---|---|
| 1–8 | Maya, Jonas, Aisha, Tomasz, Lena, Kofi, Sofia, Ravi | The partners in our Excel "brainbae_session_requests". Their `can_help` covers every subject they were asked for there. |
| 9–24 | Sara, Nina, Julia, Emma, Leon, Ben, Zuzanna, Ola, Marta, Lukas, Iga, Hannah, Chloe, Wiktor, Oskar, Mateo | The requesters in the same Excel. Year and field come from one of their rows; names that appear with different years or fields are listed on the `/check` page. |
| 25–30 | Zofia, Oliver, Daniel, Mei, Anna, Yusuf | Extra profiles to reach about 30 students (our v0.5 goal) and to cover Ukrainian, the one quiz language nobody from the Excel speaks. |

The Excel has only names, year, field and subjects. We filled in availability,
languages, study style and session length (the quiz questions) ourselves.

## session_requests.csv – request history + new requests

The first 11 columns are the columns of our Excel; R001–R034 were copied from it.

- `timestamp`: only the date was copied (the time of day was cut off in our copy).
- `session_date`, `time_slot_1–3`, `session_length`, `language`, `matched_by`: new in 0.5,
  filled for requests sent from the app, empty for the history.
- The `status` of past requests is used in matching: partners who declined many
  requests lose up to 10 points.

The `/check` page lists what the data checks found, for example first names that
appear with different years or fields (Ben, Emma, Julia, Leon, Lukas, Marta, Ola,
Zuzanna). This comes from the AI-generated Excel; a student id column would fix it.

## test_profiles.csv – 5 test cases

Quiz answers with the partner we expect (T1 → Maya, T2 → Ravi, T3 → Kofi,
T4 → Lena, T5 → Sofia). Used by `check_matches.py` and the `/check` page.
