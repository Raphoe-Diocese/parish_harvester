"""Fail loudly when any parish is filed under the wrong diocese.

Frank 11/12/2026: Achonry parishes (Foxford, Gurteen, Ballaghaderreen) were
showing on the Derry and Clogher pages, Cloghan-Banagher (Ardagh &
Clonmacnoise) on Achonry, Armagh's Donaghmore contact carried Dromore's key,
and Raphoe's "missing" list had Derry's Burt, Inch & Fahan. Each slipped in
through a different file. This check reads every one of them against the
single answer in harvester/diocese_membership.py (the evidence files).

Checks
  1. A parish key is on at most one diocese's harvest list.
  2. A parish's own pages are not on another diocese's official website.
  3. Recipes: each file sits in its parish's diocese folder (or is a marked
     same-diocese copy of a parish there); recipe "diocese" matches the folder.
  4. Contacts: every key is that diocese's parish (or a same-diocese copy).
  5. Christmas (parishes/christmas_2026) and What's on (events_reviewed*.json)
     data name only parishes of that diocese.
  6. missing_parishes.json: real diocese, and not a parish already listed.
  7. parish_status.json: each parish's diocese label matches its list.
  8. Published pages under docs/: no parish page, diocese-page link or
     parish A–Z link puts a parish in another diocese's folder.
  9. No A–Z list shows another diocese's combined parish name (Cloyne's
     Milford shown as "Milford & Rathmullan") or a "(misfiled)" copy.
 10. Amalgamated / joint-newsletter parishes are shown once (Frank 12/12/2026):
     a recipe saying "same newsletter as X" (alias_of / duplicate_of) must be
     in parish_aliases.ALIAS_TO_CANONICAL; no parish is listed twice under two
     names ("Garvagh" and "Garvagh (Errigal)"); and missing_parishes.json may
     not list an area that a listed parish already covers (Doe is part of
     Dunfanaghy & Creeslough, Lettermacaward of Dungloe).

Usage: python scripts/check_diocese_placement.py [--repo PATH]
Exit 1 if anything is misplaced (tests/test_diocese_placement.py runs this).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester import diocese_membership as dm  # noqa: E402
from harvester.parish_aliases import COMBINED_DISPLAY_NAMES  # noqa: E402

# Official diocesan websites. A parish whose page lives on another diocese's
# site is almost certainly filed under the wrong diocese.
DIOCESE_HOSTS: dict[str, set[str]] = {
    "achonrydiocese.org": {"achonry"},
    "achonryelphin.ie": {"achonry", "elphin"},  # shared site
    "ardaghdiocese.org": {"ardagh"},
    "armagharchdiocese.org": {"armagh"},
    "cashel-emly.ie": {"cashel_and_emly"},
    "clogherdiocese.ie": {"clogher"},
    "clonfertgalway.ie": {"clonfert", "galway"},  # shared site (one bishop)
    "cloynediocese.ie": {"cloyne"},
    "corkandross.org": {"cork_and_ross"},
    "derrydiocese.org": {"derry"},
    "downandconnor.org": {"down_and_connor"},
    "dromorediocese.org": {"dromore"},
    "dublindiocese.ie": {"dublin"},
    "ferns.ie": {"ferns"},
    "galwaydiocese.ie": {"galway"},
    "dioceseofkerry.ie": {"kerry"},
    "kandle.ie": {"kildare_and_leighlin"},
    "killaladiocese.org": {"killala"},
    "killaloediocese.ie": {"killaloe"},
    "kilmorediocese.ie": {"kilmore"},
    "limerickdiocese.org": {"limerick"},
    "dioceseofmeath.ie": {"meath"},
    "ossory.ie": {"ossory"},
    "raphoediocese.ie": {"raphoe"},
    "tuamarchdiocese.org": {"tuam"},
    "waterfordlismore.ie": {"waterford_and_lismore"},
}

# Recipe files allowed without an evidence block: dm.RECIPE_ONLY_PARISHES.
RECIPE_ONLY_OK = {(f, k) for f, keys in dm.RECIPE_ONLY_PARISHES.items() for k in keys}


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


def _load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _evidence_hosts(path: Path) -> dict[str, set[str]]:
    """{parish key: hosts of its '# page:' line and URLs} for one evidence file."""
    out: dict[str, set[str]] = {}
    blocks: list[tuple[str | None, str, list[str]]] = []
    name, override, urls = "", None, []
    header = re.compile(r"#\s*[-–—]{2,}\s*(.+?)\s*[-–—]{2,}\s*$")
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        m = header.match(line)
        if m:
            blocks.append((override, name, urls))
            name, override, urls = m.group(1).strip(), None, []
            continue
        low = line.lower()
        if low.startswith("# key:"):
            override = line.split(":", 1)[1].strip()
        elif low.startswith("# page:"):
            urls.append(line.split(":", 1)[1].strip())
        elif re.sub(r"^[\-\*•]\s+", "", line).startswith("http"):
            urls.append(re.sub(r"^[\-\*•]\s+", "", line))
    blocks.append((override, name, urls))
    for override, name, block_urls in blocks:
        real = [u for u in block_urls if u.startswith("http")]
        if not real:
            continue
        # key from the first harvested URL (not the page line), like the harvester
        harvested = [u for u in real]
        key = override or dm._url_to_key(harvested[0], name)
        out.setdefault(key, set()).update(_host(u) for u in real)
    return out


def check(repo: Path = REPO) -> list[str]:
    parishes = repo / "parishes"
    dm.clear_cache()
    folders = dm.dioceses(parishes)
    members = {f: dm.evidence_keys(f, parishes) for f in folders}
    home: dict[str, list[str]] = {}
    for f, keys in members.items():
        for k in keys:
            home.setdefault(k, []).append(f)
    errors: list[str] = []

    def other_home(key: str, folder: str) -> str | None:
        homes = [h for h in home.get(key, []) if h != folder]
        return homes[0] if homes and folder not in home.get(key, []) else None

    # 1. one diocese per key
    for k, hs in sorted(home.items()):
        if len(hs) > 1:
            errors.append(f"key '{k}' is on more than one diocese list: {', '.join(hs)} "
                          "(parish_status is keyed by parish key, so pages would mix them up)")

    # 2. parish pages hosted on another diocese's website
    stems = dm._evidence_stems(str(parishes))
    for f in folders:
        path = parishes / f"{stems[f]}_bulletin_urls.txt"
        for key, hosts in _evidence_hosts(path).items():
            for h in hosts:
                owners = next((v for site, v in DIOCESE_HOSTS.items() if h == site or h.endswith("." + site)), None)
                if owners and f not in owners:
                    errors.append(f"{path.name}: '{key}' uses {h}, the website of "
                                  f"{'/'.join(sorted(owners))}, not {f}")

    # 3. recipes
    try:
        from harvester.parish_aliases import ALIAS_TO_CANONICAL
    except Exception:  # pragma: no cover - aliases module always present in the repo
        ALIAS_TO_CANONICAL = {}
    recipes = parishes / "recipes"
    for path in sorted(recipes.glob("*/*.json")):
        folder, key = path.parent.name, path.stem
        rel = path.relative_to(repo)
        data = _load(path, {})
        if not isinstance(data, dict):
            continue
        if folder == "unknown":
            if key in home:
                errors.append(f"{rel}: '{key}' is a {home[key][0]} parish; the recipe belongs in recipes/{home[key][0]}/")
            continue
        if folder not in members:
            errors.append(f"{rel}: '{folder}' is not a diocese in parishes/dioceses.json")
            continue
        declared = str(data.get("diocese") or "").strip()
        if declared and dm.folder_for(declared) != folder:
            errors.append(f"{rel}: recipe says diocese '{declared}' but sits in recipes/{folder}/")
        if key in members[folder] or (folder, key) in RECIPE_ONLY_OK:
            continue
        if (elsewhere := other_home(key, folder)):
            errors.append(f"{rel}: '{key}' is a {elsewhere} parish, filed under {folder}")
            continue
        targets = {str(data.get(f) or "").strip() for f in ("alias_of", "duplicate_of")}
        targets.add(ALIAS_TO_CANONICAL.get(key, ""))
        targets.discard("")
        if targets & members[folder]:
            continue
        wrong = sorted({h for t in targets for h in home.get(t, [])} - {folder})
        if wrong:
            errors.append(f"{rel}: copy of a {', '.join(wrong)} parish ({', '.join(sorted(targets))}), filed under {folder}")
        else:
            errors.append(f"{rel}: '{key}' is on no diocese list — add it to the "
                          f"{folder} evidence file, mark it alias_of a {folder} parish, or delete it")

    # 4. contacts
    for f in folders:
        stem = stems[f]
        cpath = parishes / f"{stem}_contacts.json"
        contacts = _load(cpath, {})
        for key in contacts if isinstance(contacts, dict) else []:
            if key in members[f]:
                continue
            if (elsewhere := other_home(key, f)):
                errors.append(f"{cpath.name}: '{key}' is a {elsewhere} parish")
                continue
            recipe = _load(recipes / f / f"{key}.json", {})
            targets = {str(recipe.get(x) or "").strip() for x in ("alias_of", "duplicate_of")} if isinstance(recipe, dict) else set()
            targets.add(ALIAS_TO_CANONICAL.get(key, ""))
            if not (targets & members[f]):
                errors.append(f"{cpath.name}: '{key}' is not a {f} parish (not on its list)")

    # 5. Christmas and What's on data
    for path in sorted((parishes / "christmas_2026").glob("*.json")):
        data = _load(path, {})
        folder = str(data.get("diocese") or "")
        if folder != path.stem:
            errors.append(f"christmas_2026/{path.name}: says diocese '{folder}' but the file is {path.stem}")
        for key in (data.get("parishes") or {}):
            if key not in members.get(path.stem, ()):
                where = ", ".join(home.get(key, [])) or "no list"
                errors.append(f"christmas_2026/{path.name}: '{key}' is not a {path.stem} parish ({where})")
    for name in ("events_reviewed.json", "events_reviewed_web.json"):
        data = _load(parishes / name, {})
        for key, rec in (data.get("parishes") or {}).items():
            folder = rec.get("folder")
            hs = home.get(key, [])
            if folder and folder not in hs:
                errors.append(f"{name}: '{key}' filed under {folder} but it is on {', '.join(hs) or 'no list'}")
            if not folder and len(hs) != 1:
                errors.append(f"{name}: '{key}' has no folder and is on {', '.join(hs) or 'no list'}")

    # 6. missing_parishes
    display = {}
    for f in folders:
        for key, name in dm.parse_evidence_parishes(parishes / f"{stems[f]}_bulletin_urls.txt"):
            display.setdefault(_norm(name), set()).add(f)
    for row in (_load(parishes / "missing_parishes.json", {}).get("parishes") or []):
        key, name, folder = row.get("key"), row.get("name", ""), row.get("diocese")
        if folder not in members:
            errors.append(f"missing_parishes.json: '{key}' has unknown diocese '{folder}'")
            continue
        if key in home:
            errors.append(f"missing_parishes.json: '{key}' is already a {home[key][0]} parish")
        for part in re.split(r"[,&/()]| and ", name):
            others = display.get(_norm(part), set()) - {folder}
            if _norm(part) and others and folder not in display.get(_norm(part), set()):
                errors.append(f"missing_parishes.json: '{name}' ({folder}) — '{part.strip()}' is a "
                              f"{', '.join(sorted(others))} parish")

    # 7. parish_status labels
    status = (_load(parishes / "parish_status.json", {}).get("parishes") or {})
    labels: dict[str, Counter] = {f: Counter() for f in folders}
    for key, row in status.items():
        if len(home.get(key, [])) == 1 and isinstance(row, dict) and row.get("diocese"):
            labels[home[key][0]][row["diocese"]] += 1
    for key, row in status.items():
        hs = home.get(key, [])
        if len(hs) != 1 or not isinstance(row, dict) or not row.get("diocese"):
            continue
        usual = labels[hs[0]].most_common(1)[0][0]
        if row["diocese"] != usual:
            errors.append(f"parish_status.json: '{key}' says '{row['diocese']}' but it is a {hs[0]} parish ('{usual}')")

    # 8. published pages in docs/
    docs = repo / "docs"
    redirect = re.compile(r'http-equiv="refresh"', re.I)
    for page in sorted((docs / "parishes").glob("*/*.html")) if (docs / "parishes").is_dir() else []:
        folder = page.parent.name
        base = re.sub(r"(-issue-\d{4}-\d{2}-\d{2})?(-ocr|-pdf)?$", "", page.stem)
        if folder not in members or base in members[folder]:
            continue
        if (elsewhere := other_home(base, folder)) and not redirect.search(page.read_text(encoding="utf-8", errors="ignore")[:3000]):
            errors.append(f"docs/parishes/{folder}/{page.name}: page of a {elsewhere} parish in the {folder} folder")
    grid = re.compile(r'<ul id="parish-grid"[^>]*>(.*?)</ul>', re.S)
    pages = (sorted(docs.glob("dioceses/*/index.html")) + sorted(docs.glob("parishes/*/*.html"))
             + sorted(docs.glob("bulletins/*-20??-??-??*.html")))
    for page in pages:
        text = page.read_text(encoding="utf-8", errors="ignore")
        if page.parts[-3] == "dioceses":
            folder = dm.folder_for(page.parent.name)
        elif page.parent.name == "bulletins":
            folder = dm.folder_for(re.sub(r"-20\d\d-\d\d-\d\d.*$", "", page.stem))
        else:
            folder = page.parent.name
        if folder not in members:
            continue
        for g in grid.findall(text):
            for href in re.findall(r'href="([^"]+)"', g):
                m = re.search(r'(?:parishes/([a-z_]+)/)?([a-z0-9_-]+)\.html$', href)
                if not m or href.startswith("http"):
                    continue
                link_folder, key = m.group(1) or folder, m.group(2)
                if link_folder != folder:
                    errors.append(f"{page.relative_to(repo)}: A–Z list links to another diocese's parish {href}")
                    continue
                if key in members[folder]:
                    continue
                target = docs / "parishes" / folder / f"{key}.html"
                if target.is_file() and redirect.search(target.read_text(encoding="utf-8", errors="ignore")[:3000]):
                    continue  # same-folder redirect stub (e.g. cork_and_ross/togher.html)
                where = other_home(key, folder)
                errors.append(f"{page.relative_to(repo)}: A–Z list has {key}, "
                              + (f"a {where} parish" if where else f"not a {folder} parish"))
            # 9. names: another diocese's combined name, or a "(misfiled)" copy
            for label in re.findall(r'<a class="parish-link"[^>]*>(.*?)</a>', g):
                label = html.unescape(re.sub(r"<[^>]+>", "", label)).strip()
                if "misfiled" in label.lower():
                    errors.append(f"{page.relative_to(repo)}: A–Z list shows '{label}'")
                variants = {label, re.sub(r"\s*parish$", "", label, flags=re.I),
                            re.sub(r"\s*\(.*?\)", "", label).strip()}
                named = set().union(*(dm.name_dioceses(v, parishes) for v in variants))
                if named and folder not in named:
                    errors.append(f"{page.relative_to(repo)}: A–Z list shows '{label}', "
                                  f"a {'/'.join(sorted(named))} parish, on a {folder} page")
                for key, combined in COMBINED_DISPLAY_NAMES.items():
                    hs = home.get(key, [])
                    if label == combined and hs and folder not in hs:
                        errors.append(f"{page.relative_to(repo)}: A–Z list shows '{label}', "
                                      f"the {hs[0]} parish, on a {folder} page")
    # 10. amalgamated / joint-newsletter parishes shown once
    from harvester.parish_aliases import ALIAS_TO_CANONICAL as aliases
    for path in sorted(recipes.glob("*/*.json")):
        folder, key = path.parent.name, path.stem
        if folder not in members or key not in members[folder] or key in aliases:
            continue
        data = _load(path, {})
        target = str(data.get("alias_of") or data.get("duplicate_of") or "").strip() if isinstance(data, dict) else ""
        if target and target in members[folder]:
            errors.append(f"{path.relative_to(repo)}: '{key}' shares {target}'s newsletter / is the same parish "
                          f"but is not in parish_aliases.ALIAS_TO_CANONICAL, so the site lists it as a separate "
                          f"parish with no newsletter")
    for f in folders:
        entries = dm.parse_evidence_parishes(parishes / f"{stems[f]}_bulletin_urls.txt")
        live = [(k, n) for k, n in entries if k not in aliases]
        for k, n in live:
            base = _norm(n)
            if len(base) < 4 or (f, k) in SAME_NAME_OK:
                continue
            for k2, n2 in live:
                for label in {n2, COMBINED_DISPLAY_NAMES.get(k2, n2)}:
                    if k2 != k and re.sub(r"[^a-z]", "", n.lower()) != re.sub(r"[^a-z]", "", label.lower()) \
                            and base in _name_tokens(label):
                        errors.append(f"{stems[f]}_bulletin_urls.txt: '{n}' [{k}] is also named inside '{label}' "
                                      f"[{k2}] — same parish twice? Alias one to the other (or add to "
                                      f"SAME_NAME_OK with a reason)")
                        break
    for row in (_load(parishes / "missing_parishes.json", {}).get("parishes") or []):
        folder = row.get("diocese")
        if folder not in members:
            continue
        names = [n for _k, n in dm.parse_evidence_parishes(parishes / f"{stems[folder]}_bulletin_urls.txt")]
        names += [COMBINED_DISPLAY_NAMES[k] for k in members[folder] if k in COMBINED_DISPLAY_NAMES]
        for tok in _name_tokens(row.get("name", "")):
            hit = next((n for n in names if tok in _name_tokens(n)), None)
            if hit:
                errors.append(f"missing_parishes.json: '{row.get('name')}' ({folder}) — '{tok}' is already covered by "
                              f"the listed parish '{hit}'")
    return errors


# Different places that happen to share a name inside another parish's name.
SAME_NAME_OK = {
    ("waterford_and_lismore", "ballyduff"): "Ballyduff (Upper, near Lismore) is not the Ballyduff of Portlaw & Ballyduff",
}


def _name_tokens(name: str) -> set[str]:
    raw = re.sub(r"&#8217;|’", "'", (name or "").lower())
    parts = re.split(r"[()&,/;–\-]| and | includes | with |amalgamated|bulletin", raw)
    return {_norm(p) for p in parts if len(_norm(p)) >= 4}


def _norm(name: str) -> str:
    return re.sub(r"[^a-z]", "", re.sub(r"\(.*?\)", "", (name or "").lower()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=str(REPO))
    args = parser.parse_args(argv)
    errors = check(Path(args.repo))
    for line in errors:
        print(f"MISPLACED: {line}")
    print(f"Diocese placement: {'OK' if not errors else f'{len(errors)} problem(s)'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
