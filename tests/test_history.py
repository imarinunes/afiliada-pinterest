from datetime import date, timedelta

from robo.history import load_history, recently_posted, save_history


def test_history_roundtrip(tmp_path):
    p = tmp_path / "h.json"
    h = {"1": date(2026, 12, 1), "2": date(2026, 11, 2)}
    save_history(str(p), h)
    assert load_history(str(p)) == h


def test_missing_history_is_empty(tmp_path):
    assert load_history(str(tmp_path / "nao_existe.json")) == {}


def test_recently_posted_60_days():
    today = date(2026, 12, 17)
    h = {"a": today - timedelta(days=59), "b": today - timedelta(days=61)}
    assert recently_posted(h, today, 60) == {"a"}
