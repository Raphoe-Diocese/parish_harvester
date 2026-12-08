"""Repair public-slug PDF references already baked into a Pages snapshot."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from harvester.diocese_intro import recipe_folder_name

# Restrict changes to existing published mega assets and relative site URLs.
_LINK = re.compile(
    r'''(?P<prefix>(?P<quote>['"])(?:/|(?:\.\./)+)mega_pdf/)'''
    r'(?P<stem>[a-z][a-z0-9_]*)_mega_bulletin'
    r'''(?P<suffix>\.pdf|_p1\.jpg)(?=[?#'"])'''
)


def update_links(site: Path) -> int:
    paths = [site / "index.html", *(site / "dioceses").glob("*/index.html")]
    changed = 0
    for path in paths:
        if not path.is_file():
            continue
        original = path.read_text(encoding="utf-8")
        renamed: dict[str, str] = {}

        def canonical(match: re.Match[str]) -> str:
            stem = match["stem"]
            short = recipe_folder_name(stem)
            if short == stem:
                return match[0]
            suffix = match["suffix"]
            filename = f"{short}_mega_bulletin{suffix}"
            if not (site / "mega_pdf" / filename).is_file():
                return match[0]
            renamed[f"{stem}_mega_bulletin{suffix}"] = filename
            return match["prefix"] + filename

        output = _LINK.sub(canonical, original)
        for wrong, correct in renamed.items():
            output = output.replace(f'download="{wrong}"', f'download="{correct}"')
        if output != original:
            path.write_text(output, encoding="utf-8")
            changed += 1
    return changed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    args = parser.parse_args()
    print(f"Canonical mega PDF links updated on {update_links(args.site)} pages.")
