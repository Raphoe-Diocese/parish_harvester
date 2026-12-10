import json
import sys

from harvester.recipe_health import apply_dns_inactive_flags
from harvester.site_health import record_probe, should_mark_inactive
from scripts import run_site_health


def _evidence(path, hosts):
    text = [
        f"# --- Parish name {i} ---\n# key: known-parish\nhttps://{host}/\n"
        for i, host in enumerate(hosts)
    ]
    path.write_text("\n".join(text), encoding="utf-8")
    return path


def test_dns_probes_use_harvest_key_and_do_not_double_count(tmp_path, monkeypatch):
    sources = _evidence(tmp_path / "demo_bulletin_urls.txt", ["one.example", "one.example"])
    status = tmp_path / "health.json"
    calls = []

    def probe(host):
        calls.append(host)
        return "nxdomain"

    monkeypatch.setattr(run_site_health, "probe_dns", probe)
    monkeypatch.setattr(sys, "argv", ["run_site_health.py", "--evidence", str(sources), "--health-file", str(status)])
    run_site_health.main()
    data = json.loads(status.read_text())["parishes"]
    assert calls == ["one.example"]
    assert list(data) == ["known-parish"]
    assert data["known-parish"]["nxdomain_strikes"] == 1


def test_conflicting_evidence_hosts_cannot_make_a_dns_strike(tmp_path, monkeypatch):
    sources = _evidence(tmp_path / "demo_bulletin_urls.txt", ["old.example", "current.example"])
    status = tmp_path / "health.json"
    calls = []
    monkeypatch.setattr(run_site_health, "probe_dns", calls.append)
    monkeypatch.setattr(sys, "argv", ["run_site_health.py", "--evidence", str(sources), "--health-file", str(status)])
    run_site_health.main()
    assert calls == [] and not status.exists()


def test_moves_and_transient_errors_interrupt_strike_sequence(tmp_path):
    status = tmp_path / "health.json"
    record_probe("known-parish", "https://old.example/", "nxdomain", path=status)
    r = record_probe("known-parish", "http://new.example/", "nxdomain", path=status)
    assert not should_mark_inactive(r) and r["nxdomain_strikes"] == 1
    record_probe("known-parish", "http://new.example/", "error", path=status)
    r = record_probe("known-parish", "http://new.example/", "nxdomain", path=status)
    assert not should_mark_inactive(r) and r["nxdomain_strikes"] == 1
    assert should_mark_inactive(record_probe("known-parish", "http://new.example/", "nxdomain", path=status))


def test_only_dns_disabled_recipe_retries_after_exact_host_recovers(tmp_path):
    folder = tmp_path / "recipes" / "raphoe"
    folder.mkdir(parents=True)
    auto = folder / "auto.json"
    manual = folder / "manual.json"
    auto.write_text(json.dumps({"status": "inactive", "inactive_reason": "dns_nxdomain_2_strike",
                                "start_url": "http://live.example/"}))
    manual.write_text(json.dumps({"status": "inactive", "start_url": "http://live.example/"}))
    status = tmp_path / "health.json"
    record_probe("auto", "https://retired.example/", "ok", path=status)
    assert apply_dns_inactive_flags(parishes_dir=tmp_path, health_path=status)["reactivated"] == []
    for key in ("auto", "manual"):
        record_probe(key, "http://live.example/", "ok", path=status)
    assert apply_dns_inactive_flags(parishes_dir=tmp_path, health_path=status)["reactivated"] == ["auto"]
    assert "status" not in json.loads(auto.read_text())
    assert json.loads(manual.read_text())["status"] == "inactive"


def test_incomplete_health_record_cannot_disable_a_site(tmp_path):
    folder = tmp_path / "recipes" / "raphoe"
    folder.mkdir(parents=True)
    (folder / "auto.json").write_text(json.dumps({"start_url": "http://live.example/"}))
    status = tmp_path / "health.json"
    status.write_text(json.dumps({"parishes": {"auto": {"last_result": "nxdomain", "nxdomain_strikes": 2}}}))
    assert apply_dns_inactive_flags(parishes_dir=tmp_path, health_path=status)["flagged"] == []


def test_default_probe_includes_diocese_without_diocese_in_filename(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "parishes"
    folder.mkdir()
    _evidence(folder / "down_and_connor_bulletin_urls.txt", ["known.example"])
    calls = []
    def probe(host):
        calls.append(host)
        return "ok"
    monkeypatch.setattr(run_site_health, "probe_dns", probe)
    monkeypatch.setattr(sys, "argv", ["run_site_health.py", "--health-file", str(tmp_path / "health.json")])
    run_site_health.main()
    assert calls == ["known.example"]
