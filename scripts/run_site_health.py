#!/usr/bin/env python3
"""Probe parish URLs for DNS health (NXDOMAIN only — never marks slow sites dead)."""

from __future__ import annotations

import argparse
from pathlib import Path

from harvester.fetcher import parse_evidence_file
from harvester.site_health import (
    DEFAULT_HEALTH_PATH,
    hostname_from_url,
    probe_dns,
    record_probe,
    should_mark_inactive,
)

def _parish_keys_from_evidence(path: Path) -> list[tuple[str, str]]:
    """Use the same source keys as the harvest, including explicit overrides."""
    suffix = "_bulletin_urls.txt"
    if not path.name.endswith(suffix):
        raise ValueError(f"Expected a {suffix} evidence file: {path}")
    return [
        (entry.key, entry.example_url)
        for entry in parse_evidence_file(path.name.removesuffix(suffix), path.parent)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="DNS health probe for parish bulletin URLs")
    parser.add_argument(
        "--evidence",
        type=Path,
        action="append",
        help="Path to parishes/*_bulletin_urls.txt (repeatable)",
    )
    parser.add_argument("--health-file", type=Path, default=DEFAULT_HEALTH_PATH)
    args = parser.parse_args()

    evidence_paths = args.evidence or sorted(Path("parishes").glob("*_bulletin_urls.txt"))
    if not evidence_paths:
        print("No evidence files found.")
        return

    inactive_candidates: list[str] = []
    sources: dict[str, dict[str, str]] = {}
    results: dict[str, str] = {}
    for evidence in evidence_paths:
        if not evidence.exists():
            print(f"Skip missing: {evidence}")
            continue
        for parish_key, url in _parish_keys_from_evidence(evidence):
            host = hostname_from_url(url)
            if not host:
                continue
            sources.setdefault(parish_key, {}).setdefault(host, url)

    for parish_key, hosts in sources.items():
        if len(hosts) != 1:
            print(f"{parish_key}: multiple evidence hosts; no automatic DNS strike")
            continue
        host, url = next(iter(hosts.items()))
        if host not in results:
            results[host] = probe_dns(host)
        result = results[host]
        entry = record_probe(parish_key, url, result, path=args.health_file)
        status = entry.get("status", result)
        print(f"{parish_key}: {host} -> {status}")
        if should_mark_inactive(entry):
            inactive_candidates.append(parish_key)

    if inactive_candidates:
        print("\nInactive candidates (2+ NXDOMAIN strikes):")
        for key in inactive_candidates:
            print(f"  - {key}")
        print("Review recipes and mark inactive manually or via a future auto-recipe updater.")
    else:
        print("\nNo parishes ready for automatic inactive marking.")


if __name__ == "__main__":
    main()
