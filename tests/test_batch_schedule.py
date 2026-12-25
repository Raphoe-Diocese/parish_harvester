"""The old search job asks parish websites once a week only (Frank, 25/12/2026)."""
from pathlib import Path

FLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "batch-bulletin-discovery.yml"


def test_runs_once_a_week_before_the_harvest():
    text = FLOW.read_text(encoding="utf-8")
    crons = [line.split("cron:")[1].strip() for line in text.splitlines() if "cron:" in line]
    assert crons == ["'15 10 * * 0'"]
    assert "timezone: 'Europe/Dublin'" in text


def test_finding_websites_does_not_start_it():
    other = FLOW.with_name("find-parish-websites.yml").read_text(encoding="utf-8")
    assert "batch-bulletin-discovery.yml/dispatches" not in other
