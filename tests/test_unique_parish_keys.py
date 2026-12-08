"""Every parish key must be unique across dioceses (a shared key shares recipe, status and pages)."""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from harvester.parish_aliases import resolve_legacy_key
from harvester.replay import recipe_path_for

PARISHES = Path(__file__).resolve().parent.parent / "parishes"


def test_no_parish_key_is_shared_between_dioceses():
    seen = defaultdict(set)
    for path in PARISHES.glob("*_bulletin_urls.txt"):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"#\s*key:\s*(\S+)", line.strip(), re.I)
            if m:
                seen[m.group(1)].add(path.name)
    assert {k: v for k, v in seen.items() if len(v) > 1} == {}


def test_cork_togher_does_not_resolve_to_armagh_recipe():
    assert resolve_legacy_key("cork_and_ross", "togher") == "togher-cork"
    assert resolve_legacy_key("armagh", "togher") == "togher"
    assert recipe_path_for("togher-cork", PARISHES).parent.name != "armagh"
    assert recipe_path_for("togher", PARISHES).parent.name == "armagh"
