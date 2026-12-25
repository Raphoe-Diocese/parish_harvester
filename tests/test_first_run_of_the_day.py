"""Sunday's second run fetching the first one's parts: "none" and "GitHub did not answer" are not the same."""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAKE = """#!/usr/bin/env bash
[ -z "${BROKEN:-}" ] || exit 1
case "$*" in
  *workflows/harvest.yml/runs*) echo 7 ;;
  *artifacts*) echo "${COUNT:-1}" ;;
  "run download"*) while [ "$1" != --dir ]; do shift; done; mkdir -p "$2/Bulletins"; echo '{}' > "$2/Bulletins/report.json" ;;
esac
"""


def _run(tmp_path: Path, script: str, *args: str, **env: str) -> subprocess.CompletedProcess:
    gh = tmp_path / "gh"
    gh.write_text(FAKE)
    gh.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "GITHUB_REPOSITORY": "a/b", "RETRY_WAIT": "0", **env}
    return subprocess.run(["bash", str(ROOT / "scripts" / script), *args], env=env, cwd=ROOT, capture_output=True, text=True)


def test_the_part_is_fetched_and_none_is_not_an_error(tmp_path):
    assert _run(tmp_path, "first_run_of_the_day.sh", "harvest-slice-x", str(tmp_path / "a")).returncode == 0
    assert (tmp_path / "a" / "Bulletins" / "report.json").is_file()
    assert _run(tmp_path, "first_run_of_the_day.sh", "harvest-slice-x", str(tmp_path / "b"), COUNT="0").returncode == 0
    assert not (tmp_path / "b").exists()


def test_github_not_answering_fails(tmp_path):
    assert _run(tmp_path, "first_run_of_the_day.sh", "harvest-slice-x", str(tmp_path / "c"), BROKEN="1").returncode != 0


def test_only_a_diocese_without_a_part_gets_the_first_runs(tmp_path):
    kept = tmp_path / "s" / "harvest-slice-raphoe_diocese" / "Bulletins"
    kept.mkdir(parents=True)
    (kept / "report.json").write_text("second")
    done = _run(tmp_path, "restore_first_parts.sh", str(tmp_path / "s"))
    assert done.returncode == 0, done.stderr
    assert (kept / "report.json").read_text() == "second"
    assert (tmp_path / "s" / "harvest-slice-derry_diocese" / "Bulletins" / "report.json").is_file()
