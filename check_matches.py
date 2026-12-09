"""Manual check from the building plan: 5 test profiles, expected vs. suggested partner.

    python check_matches.py        # rule-based matching
    python check_matches.py --ai   # also ask the AI (needs ANTHROPIC_API_KEY)

The same check is shown in the app at /check.
"""

import sys

from data_store import data_checks, read_table
from matcher import find_match


def load_test_profiles():
    profiles = []
    for row in read_table("test_profiles", "test_id"):
        split = lambda v: [x.strip() for x in v.split(";") if x.strip()]  # noqa: E731
        profiles.append({
            "test_id": row["test_id"],
            "description": row["description"],
            "expected": row["expected_partner"],
            "quiz": {
                "need_help": split(row["need_help"]),
                "can_help": split(row["can_help"]),
                "availability": split(row["availability"]),
                "languages": split(row["languages"]),
                "study_style": row["study_style"],
                "session_length": int(row["session_length"]),
            },
        })
    return profiles


def run_checks(use_ai=False):
    results = []
    for p in load_test_profiles():
        match = find_match(p["quiz"], use_ai=use_ai)
        got = match["student"]["first_name"] if match else "(no match)"
        results.append({**p, "got": got, "ok": got == p["expected"], "match": match})
    return results


if __name__ == "__main__":
    use_ai = "--ai" in sys.argv
    results = run_checks(use_ai)
    for r in results:
        m = r["match"] or {}
        mark = "OK  " if r["ok"] else "FAIL"
        print(f"{mark} {r['test_id']} expected {r['expected']:<7} got {r['got']:<7} "
              f"score {m.get('score', '-'):>3}  via {m.get('source', '-')}  | {r['description']}")
    passed = sum(r["ok"] for r in results)
    print(f"\n{passed} of {len(results)} test profiles match the expected partner.\n")
    print("Data checks:")
    for level, message in data_checks():
        print(f"  [{level}] {message}")
    sys.exit(0 if passed == len(results) else 1)
