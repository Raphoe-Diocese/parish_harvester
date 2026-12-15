#!/usr/bin/env python3
"""count-1213: right-newsletter counts for 06/12/2026 and 13/12/2026 (read-only over git snapshots).

  python3 -I audit/count-1213/scripts/count_1213.py snapshot LABEL [--pypdf]
  python3 -I audit/count-1213/scripts/count_1213.py merge

LABEL is one of 0612_mon, 0612_wed, 1213_mon, 1213_wed (see LABELS).
snapshot: reads Bulletins/report.json and PDFs from the git commit (never checked out).
  Writes audit/count-1213/snapshots/LABEL.csv (one row per parish key),
         audit/count-1213/snapshots/LABEL.summary.json,
         audit/count-1213/rules/LABEL.csv (rule verdicts via the repo's own date and identity code).
  Scratch (git archive of harvester/ parishes/ scripts/, pypdf first-page text) goes to api-data/count-1213/.
merge: 13/12 verdicts from the 15/12 audit (branch api/audit, final.csv), 06/12 reuse of
  identical-file verdicts, and first-pages-0612.jsonl.
"""
import csv
import hashlib
import importlib.util
import io
import json
import re
import subprocess
import sys
import tarfile
from collections import Counter
from datetime import date
from pathlib import Path

REPO = Path("/home/runner/work/parish_harvester/parish_harvester")
OUT = REPO / "audit/count-1213"
SCRATCH = REPO / "api-data/count-1213"
AUDIT_SHA = "5ea1c33d96f92bc11ffa39702bb1c1013ac710b5"  # origin/api/audit (15/12 verdicts)
CODE_REF = "97221e5fb"  # origin/main at 15/12 15:40Z: harvester, ocr and verifier code used for every snapshot
TARGET = {"2026-12-06": date(2026, 12, 6), "2026-12-13": date(2026, 12, 13)}
LABELS = {  # label: (target week, cut-off, commit as fetched)
    "0612_mon": ("2026-12-06", "Monday", "564f2350f4ee8ac38ad4089d3a883c6f8038f894"),
    "0612_wed": ("2026-12-06", "Wednesday", "e14f9eb3c"),
    "1213_mon": ("2026-12-13", "Monday", "8808ce375ef89aa3cc06cc01b29e18280567a55c"),
    "1213_wed": ("2026-12-13", "Wednesday", "97221e5fb"),
}
SNAP_FIELDS = ["label", "cutoff", "week", "snapshot_sha", "diocese", "diocese_name", "parish_key", "display_name",
               "url", "file_type", "report_bulletin_date", "report_last_pdf_sha256", "pdf_source", "pdf_path",
               "pdf_sha256", "pdf_bytes", "docs_path", "docs_sha256", "bulletins_path", "bulletins_sha256",
               "sha_matches_report", "dup_rows", "dup_display_names", "pdf_readable", "pdf_error"]
RULE_FIELDS = ["label", "week", "diocese", "parish_key", "display_name", "pdf_sha256", "date_class", "printed_date",
               "date_how", "date_evidence", "identity", "own_in_masthead", "other_in_masthead", "weak_only",
               "rule_verdict", "reason"]


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, check=True).stdout


def read_blobs(oids):
    """Yield (oid, bytes) with one persistent `git cat-file --batch` process."""
    p = subprocess.Popen(["git", "-C", str(REPO), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for oid in oids:
            p.stdin.write((oid + "\n").encode())
            p.stdin.flush()
            hdr = p.stdout.readline().split()
            data = p.stdout.read(int(hdr[2]))
            p.stdout.read(1)
            yield oid, data
    finally:
        p.stdin.close()
        p.wait()


def pymupdf_pages(data, pid):
    import pymupdf
    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            return [pid.strip_source_card(doc[i].get_text()) for i in range(min(len(doc), 60))], ""
    except Exception as e:  # not a PDF, or unreadable
        return [], f"{type(e).__name__}: {e}"[:200]


def pypdf_first_page(data):
    from pypdf import PdfReader
    try:
        r = PdfReader(io.BytesIO(data))
        return (r.pages[0].extract_text() or "")[:2500], ""
    except Exception as e:
        return "", f"{type(e).__name__}: {e}"[:200]


def snapshot(label, want_pypdf):
    week, cutoff, ref = LABELS[label]
    sha = git("rev-parse", "--verify", ref + "^{commit}").decode().strip()
    target = TARGET[week]
    root = SCRATCH / "roots" / label
    if not (root / "scripts" / "verify_parish_identity.py").is_file():
        # same code for every snapshot (main's harvester, OCR and verifier), each snapshot's own parish files
        root.mkdir(parents=True, exist_ok=True)
        for ref, paths in ((sha, ["parishes"]), (CODE_REF, ["harvester", "ocr", "scripts"])):
            data = git("archive", ref, *paths)
            with tarfile.open(fileobj=io.BytesIO(data)) as tf:
                tf.extractall(root)
    sys.path.insert(0, str(root))
    spec = importlib.util.spec_from_file_location("vpi", root / "scripts/verify_parish_identity.py")
    vpi = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vpi)  # the repo's own date reader (bf) and identity module (pid)
    pid, bf = vpi.pid, vpi.bf

    report = json.loads(git("show", f"{sha}:Bulletins/report.json"))
    status = json.loads(git("show", f"{sha}:parishes/parish_status.json"))["parishes"]
    dios = json.loads(git("show", f"{sha}:parishes/dioceses.json"))["dioceses"]
    slug_name = {d["key"]: d["display_name"] for d in dios}
    tree = {}
    for line in git("ls-tree", "-r", "-l", sha, "--", "Bulletins", "docs/parishes", "parishes/recipes").decode().splitlines():
        meta, path = line.split("\t", 1)
        tree[path] = meta.split()[2]
    recipe_slug = {}
    for path in tree:
        m = re.fullmatch(r"parishes/recipes/([^/]+)/([^/]+)\.json", path)
        if m:
            recipe_slug.setdefault(m.group(2), m.group(1))

    # 1. one row per parish key (first report row wins; later rows are counted as duplicates)
    rows, dup_count = {}, Counter()
    for r in report["downloaded"]:
        key = r.get("parish", "")
        if key in rows:
            dup_count[key] += 1
            rows[key]["dup_display_names"].append(r.get("display_name", ""))
            rows[key]["dup_rows"] += 1
            continue
        st = status.get(key, {})
        slug = recipe_slug.get(key) or next((k for k, v in slug_name.items() if v == st.get("diocese")), "")
        dio_name = st.get("diocese") or slug_name.get(slug, "")
        bpath = f"Bulletins/{r['file']}" if r.get("file") and f"Bulletins/{r['file']}" in tree else ""
        dpath = f"docs/parishes/{slug}/{key}.pdf" if slug and f"docs/parishes/{slug}/{key}.pdf" in tree else ""
        # published copy first (what readers get: docs/parishes); Bulletins/ is the harvest cache
        pdf_path = dpath or bpath
        rows[key] = {"label": label, "cutoff": cutoff, "week": week, "snapshot_sha": sha, "diocese": slug,
                     "diocese_name": dio_name, "parish_key": key, "display_name": r.get("display_name", key),
                     "url": r.get("url", ""), "file_type": r.get("file_type", ""),
                     "report_bulletin_date": r.get("bulletin_date", ""),
                     "report_last_pdf_sha256": r.get("last_pdf_sha256", ""), "pdf_path": pdf_path,
                     "pdf_source": "docs/parishes" if dpath else ("Bulletins" if bpath else ""),
                     "docs_path": dpath, "bulletins_path": bpath, "dup_rows": 0, "dup_display_names": []}

    # 2. hash every needed blob once; pages only for the primary PDF (and pypdf page 1 if asked)
    need_text = {row["pdf_path"] for row in rows.values() if row["pdf_path"]}
    oids = sorted({tree[p] for row in rows.values() for p in (row["pdf_path"], row["docs_path"], row["bulletins_path"]) if p})
    path_of = {}
    for row in rows.values():
        for p in (row["pdf_path"], row["docs_path"], row["bulletins_path"]):
            if p:
                path_of.setdefault(tree[p], p)
    info = {}
    for oid, data in read_blobs(oids):
        path = path_of[oid]
        rec = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "pages": [], "pdf_error": "",
               "p1": "", "p1_error": ""}
        if path in need_text:
            rec["pages"], rec["pdf_error"] = pymupdf_pages(data, pid)
            if want_pypdf:
                rec["p1"], rec["p1_error"] = pypdf_first_page(data)
        info[oid] = rec

    # 3. per-parish output: sha check, rule verdicts from the repo's own date and identity code
    out_rows, rule_rows, p1_cache = [], [], {}
    for key, row in rows.items():
        pdf = info.get(tree.get(row["pdf_path"], "")) if row["pdf_path"] else None
        docs = info.get(tree.get(row["docs_path"], "")) if row["docs_path"] else None
        bul = info.get(tree.get(row["bulletins_path"], "")) if row["bulletins_path"] else None
        row["pdf_sha256"] = pdf["sha256"] if pdf else ""
        row["pdf_bytes"] = pdf["bytes"] if pdf else ""
        row["docs_sha256"] = docs["sha256"] if docs else ""
        row["bulletins_sha256"] = bul["sha256"] if bul else ""
        rep = row["report_last_pdf_sha256"]
        row["sha_matches_report"] = "na" if not pdf or not rep else ("yes" if rep == pdf["sha256"] else "no")
        row["pdf_readable"] = "yes" if pdf and not pdf["pdf_error"] else ("no" if pdf else "no_pdf")
        row["pdf_error"] = pdf["pdf_error"] if pdf else "no PDF in Bulletins/ or docs/parishes/"
        row["dup_display_names"] = "|".join(row["dup_display_names"])
        out_rows.append({k: row[k] for k in SNAP_FIELDS})
        if want_pypdf and pdf:
            p1_cache[pdf["sha256"]] = {"text": pdf["p1"], "error": pdf["p1_error"]}

        # rule verdict
        pages = pdf["pages"] if pdf and not pdf["pdf_error"] else []
        text_ok = sum(len(p.strip()) for p in pages) >= 60
        rv = {"label": label, "week": week, "diocese": row["diocese"], "parish_key": key,
              "display_name": row["display_name"], "pdf_sha256": row["pdf_sha256"], "date_class": "",
              "printed_date": "", "date_how": "", "date_evidence": "", "identity": "unsure",
              "own_in_masthead": "", "other_in_masthead": "", "weak_only": "", "rule_verdict": "unsure", "reason": ""}
        if not pdf or pdf["pdf_error"]:
            rv["date_class"], rv["reason"] = "NO_PDF", "no readable PDF"
        elif not text_ok:
            rv["date_class"], rv["reason"] = "NO_TEXT", "no extractable text (image-only?)"
        else:
            d = vpi.date_class(pages, target, None, row["url"], row["report_bulletin_date"] or None)
            rv["date_class"] = {"THIS_WEEK": "in_week", "OLD": "old", "AHEAD": "ahead", "UNDATED": "undated"}[d["cls"]]
            rv["printed_date"], rv["date_how"] = d.get("date") or "", d.get("how", "")
            rv["date_evidence"] = (d.get("evidence") or "")[:160]
            terms = pid.own_terms(key, row["display_name"] or key, row["diocese"], row["url"])
            own_all = set().union(*terms.values())
            others = pid.other_parish_names(key, row["diocese_name"], own_all)
            ev = pid.judge(pages[0], " ".join(pages), terms, others)
            own_strong = bool(ev["own_anywhere"]) and not ev["weak_only"]
            if ev["other_in_masthead"] and not ev["own_in_masthead"]:
                ident = "other"
            elif own_strong:
                ident = "own_parish"
            else:
                ident = "unsure"
            rv["identity"] = ident
            rv["own_in_masthead"] = (ev["own_in_masthead"] or {}).get("term", "")
            rv["other_in_masthead"] = (ev["other_in_masthead"] or {}).get("term", "")
            rv["weak_only"] = str(bool(ev["weak_only"])).lower()
            if rv["date_class"] == "in_week" and ident == "own_parish":
                rv["rule_verdict"], rv["reason"] = "right", "in target week and masthead/page 1 names own parish"
            elif rv["date_class"] == "old" or ident == "other":
                rv["rule_verdict"] = "wrong"
                rv["reason"] = "printed date before target week" if rv["date_class"] == "old" else "another parish named in masthead"
            else:
                rv["reason"] = f"date={rv['date_class']} identity={ident}"
        rule_rows.append(rv)

    (OUT / "snapshots").mkdir(parents=True, exist_ok=True)
    (OUT / "rules").mkdir(parents=True, exist_ok=True)
    with open(OUT / "snapshots" / f"{label}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SNAP_FIELDS)
        w.writeheader()
        w.writerows(out_rows)
    with open(OUT / "rules" / f"{label}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=RULE_FIELDS)
        w.writeheader()
        w.writerows(rule_rows)
    if want_pypdf:
        (SCRATCH / "text").mkdir(parents=True, exist_ok=True)
        (SCRATCH / "text" / f"{label}.json").write_text(json.dumps(p1_cache, ensure_ascii=False), encoding="utf-8")
    summary = {"label": label, "cutoff": cutoff, "week": week, "snapshot_sha": sha,
               "report_downloaded_rows": len(report["downloaded"]), "unique_parish_keys": len(rows),
               "duplicate_rows": sum(dup_count.values()), "keys_with_pdf": sum(1 for r in out_rows if r["pdf_sha256"]),
               "unique_pdf_sha256": len({r["pdf_sha256"] for r in out_rows if r["pdf_sha256"]}),
               "pdf_unreadable": sum(1 for r in out_rows if r["pdf_readable"] == "no"),
               "sha_mismatch_vs_report": sum(1 for r in out_rows if r["sha_matches_report"] == "no"),
               "rule_verdicts": dict(Counter(r["rule_verdict"] for r in rule_rows)),
               "rule_date_class": dict(Counter(r["date_class"] for r in rule_rows)),
               "rule_identity": dict(Counter(r["identity"] for r in rule_rows))}
    (OUT / "snapshots" / f"{label}.summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def merge():
    snaps = {label: read_csv(OUT / "snapshots" / f"{label}.csv") for label in LABELS}
    rules = {label: {r["parish_key"]: r for r in read_csv(OUT / "rules" / f"{label}.csv")} for label in LABELS}
    final = list(csv.DictReader(io.StringIO(git("show", f"{AUDIT_SHA}:audit/2026-12-15/final.csv").decode("utf-8"))))
    # crosstab for the record: how the 15/12 classes line up with state
    print("15/12 final.csv state x class:", dict(Counter((r["state"], r["class"]) for r in final)))
    cls_map = {"CLEAN": "right", "BOTH": "wrong"}  # everything else (UNSURE, RULES_ONLY, HAIKU_ONLY) is unsure
    final_by = {r["parish_key"]: r for r in final}  # keys are unique in final.csv (476 rows, 476 keys); diocese slugs differ

    def v15(row):
        f = final_by.get(row.get("parish_key", ""))
        return ("no_verdict", "") if not f else (cls_map.get(f["class"], "unsure"), f["class"])

    wed13 = {r["parish_key"]: r for r in snaps["1213_wed"]}
    mon13 = {r["parish_key"]: r for r in snaps["1213_mon"]}
    numbers = {}
    for label in LABELS:
        numbers[label] = {"report_downloaded_rows": json.loads((OUT / "snapshots" / f"{label}.summary.json").read_text())["report_downloaded_rows"],
                          "unique_parish_keys": len(snaps[label]),
                          "rule": dict(Counter(r["rule_verdict"] for r in rules[label].values()))}
    # 13/12 with the 15/12 audit verdicts (matched on the same file, same sha256)
    for label, src in (("1213_wed", wed13), ("1213_mon", mon13)):
        c, cls_c = Counter(), Counter()
        for key, row in src.items():
            if label == "1213_mon" and (key not in wed13 or row["pdf_sha256"] != wed13[key]["pdf_sha256"]):
                c["unknown_file_changed_after_monday"] = c.get("unknown_file_changed_after_monday", 0) + 1
                continue
            v, cl = v15(row)
            c[v] += 1
            if cl:
                cls_c[cl] += 1
        numbers[label]["audit15"] = dict(c)
        numbers[label]["audit15_classes"] = dict(cls_c)
    # 06/12: one row per key, Wednesday file preferred, Monday-only keys kept
    keys06 = {}
    for label in ("0612_wed", "0612_mon"):
        for r in snaps[label]:
            keys06.setdefault(r["parish_key"], (label, r))
    reuse, reuse_rows, cross_key, jsonl, unreadable = Counter(), [], [], [], []
    p1 = {lbl: json.loads((SCRATCH / "text" / f"{lbl}.json").read_text(encoding="utf-8")) for lbl in ("0612_wed", "0612_mon")}
    sha13_to_keys = {}
    for r in list(wed13.values()) + list(mon13.values()):
        if r["pdf_sha256"]:
            sha13_to_keys.setdefault(r["pdf_sha256"], set()).add(r["parish_key"])
    for key, (lbl, r) in sorted(keys06.items()):
        v, cl = v15(wed13.get(key, {})) if key in wed13 and wed13[key]["pdf_sha256"] == r["pdf_sha256"] else ("no_verdict", "")
        if v == "no_verdict" and key in mon13 and mon13[key]["pdf_sha256"] == r["pdf_sha256"]:
            v, cl = v15(mon13[key])
        if r["pdf_sha256"] in sha13_to_keys and key not in sha13_to_keys[r["pdf_sha256"]]:
            cross_key.append(f"{r['diocese']}/{key}")
        if v != "no_verdict":
            reuse[v] += 1
            reuse_rows.append({"week": "2026-12-06", "diocese": r["diocese"], "parish_key": key, "source_snapshot": lbl,
                               "pdf_sha256": r["pdf_sha256"], "audit15_class": cl, "verdict_reused": v})
            continue
        if r["pdf_readable"] != "yes" or r["pdf_sha256"] not in p1[lbl]:
            unreadable.append({"parish_key": key, "source_snapshot": lbl, "pdf_path": r["pdf_path"], "reason": r["pdf_error"] or "unreadable"})
            continue
        text = p1[lbl][r["pdf_sha256"]]["text"]
        jsonl.append({"custom_id": f"2026-12-06|{r['diocese']}|{key}",
                      "text": f"Parish: {r['display_name']} ({r['diocese_name']}). Target Sunday: 06/12/2026.\n{text}"})
    with open(OUT / "first-pages-0612.jsonl", "w", encoding="utf-8") as f:
        for row in jsonl:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    for name, rows_, fields in (("reused-verdicts-0612.csv", reuse_rows, ["week", "diocese", "parish_key", "source_snapshot", "pdf_sha256", "audit15_class", "verdict_reused"]),
                                ("unreadable-0612.csv", unreadable, ["parish_key", "source_snapshot", "pdf_path", "reason"])):
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows_)
    numbers["reuse_0612"] = dict(reuse)
    numbers["cross_key_identical_0612"] = cross_key
    numbers["jsonl_rows"] = len(jsonl)
    numbers["unreadable_0612"] = len(unreadable)
    numbers["jsonl_empty_text"] = sum(1 for r in jsonl if not r["text"].split("\n", 1)[1].strip())
    numbers["0612_unique_keys"] = len(keys06)
    (OUT / "numbers.json").write_text(json.dumps(numbers, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(numbers, indent=2, ensure_ascii=False))


def main():
    args = sys.argv[1:]
    if args and args[0] == "snapshot":
        snapshot(args[1], "--pypdf" in args)
    elif args and args[0] == "merge":
        merge()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
