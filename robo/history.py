import json
import os
from datetime import date, timedelta


def load_history(path: str) -> dict[str, date]:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return {k: date.fromisoformat(v) for k, v in raw.items()}


def save_history(path: str, history: dict[str, date]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump({k: v.isoformat() for k, v in sorted(history.items())}, f, indent=1)


def recently_posted(history: dict[str, date], today: date, days: int) -> set[str]:
    limit = today - timedelta(days=days)
    return {k for k, d in history.items() if d > limit}
