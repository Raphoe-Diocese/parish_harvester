"""One diocese that hangs must not cost the whole country its newsletters.

In the practice of 25/12/2026 GitHub's own first step hung for 46 minutes at Killala. In the Sunday harvest that job would have been called "cancelled" after three hours,
and stitch, which puts the newsletters of all dioceses together, does not start after a cancelled job."""
from pathlib import Path

import yaml

JOBS = yaml.safe_load((Path(__file__).resolve().parent.parent / ".github/workflows/harvest.yml").read_text(encoding="utf-8"))["jobs"]


def test_every_step_of_a_diocese_has_its_own_limit():
    job = JOBS["diocese"]
    limits = {step["name"]: step.get("timeout-minutes") for step in job["steps"]}
    assert all(limits.values()), [name for name, limit in limits.items() if not limit]
    assert sum(limits.values()) < job["timeout-minutes"]                   # so it is always a step that fails, and never the job that is cancelled
    assert limits["Harvest one diocese"] >= 90                              # Dublin took 46 minutes on 24/12/2026


def test_the_first_step_is_tried_twice():
    first, second = JOBS["diocese"]["steps"][:2]
    assert first["uses"] == second["uses"] and first["continue-on-error"] is True and first["id"] == "checkout"
    assert second["if"] == "steps.checkout.outcome != 'success'" and "continue-on-error" not in second


def test_stitch_goes_on_without_a_diocese_that_failed():
    says = JOBS["stitch"]["if"]
    assert "always()" in says and "needs.diocese.result != 'cancelled'" in says
    dioceses = JOBS["diocese"]["strategy"]["matrix"]["diocese"]
    assert JOBS["diocese"]["strategy"]["fail-fast"] is False and len(dioceses) == len(set(dioceses)) == 26 and dioceses[:2] == ["raphoe_diocese", "dublin_diocese"]
