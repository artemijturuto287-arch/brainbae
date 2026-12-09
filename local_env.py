"""Read settings from a local .env file (never committed, see .gitignore).

Each line is KEY=value, for example:
    MAKE_WEBHOOK_URL=https://hook.eu2.make.com/abc123
    ANTHROPIC_API_KEY=...
Variables already set in the environment (e.g. on Render) win over the file.
"""

import os
from pathlib import Path


def load_env_file(path=Path(__file__).parent / ".env"):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
