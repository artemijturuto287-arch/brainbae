"""Fixed answer lists for the quick quiz.

Version 0.1 lesson: free-text subjects did not match ("Python" vs
"Programming in Python"), so every answer now comes from a fixed list.
The same spellings must be used in data/students.csv.
"""

SUBJECTS = [
    "Accounting",
    "Academic Writing",
    "Business Law",
    "Data Analysis",
    "English",
    "Finance",
    "French",
    "German",
    "Macroeconomics",
    "Management",
    "Marketing",
    "Mathematics",
    "Microeconomics",
    "Programming in Python",
    "Statistics",
    "Web Development",
]

TIMES = ["Mornings", "Afternoons", "Evenings", "Weekends"]

LANGUAGES = ["English", "Polish", "German", "Spanish", "French", "Italian", "Ukrainian"]

STUDY_STYLES = [
    "Step-by-step explanations",
    "Practice problems together",
    "Discussion and Q&A",
    "Visual: diagrams and whiteboard",
]

SESSION_LENGTHS = [45, 60, 120]  # minutes; Free has 60 only (see plans.py)

FIELDS = [
    "Accounting",
    "Computer Science",
    "Data Science",
    "Economics",
    "Finance",
    "International Business",
    "Law",
    "Management",
    "Marketing",
    "Mathematics",
    "Psychology",
    "Other",
]

YEARS = [1, 2, 3, 4, 5]

# Start times offered for a session request: 08:00, 08:30, ... 21:00
TIME_SLOTS = [f"{h:02d}:{m:02d}" for h in range(8, 22) for m in (0, 30) if (h, m) <= (21, 0)]

REQUEST_STATUSES = ["pending", "confirmed", "declined by partner"]
