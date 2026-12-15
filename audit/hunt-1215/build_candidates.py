#!/usr/bin/env python3
"""Cross-check verified batch-probe candidates against parish_status + recipes.
Run from repo root: python audit/hunt-1215/build_candidates.py"""
import csv, glob, json, os
from urllib.parse import urlparse

def host(u):
    h = (urlparse(u or "").hostname or "").lower()
    return h[4:] if h.startswith("www.") else h

d = json.load(open("docs/discovery/batch-bulletin-probes.json"))
S = json.load(open("parishes/parish_status.json"))["parishes"]
R = {}
for f in glob.glob("parishes/recipes/*/*.json"):
    R[os.path.basename(f)[:-5]] = (f, json.load(open(f, encoding="utf-8-sig")))
# other keys whose recipe or last harvest uses the same host / the same file
HOSTKEYS = {}
for _k, (_f, _rec) in R.items():
    _urls = [_rec.get("start_url", "")] + [x.get("url", "") for x in _rec.get("steps", []) if isinstance(x, dict)]
    for _u in _urls:
        if host(_u):
            HOSTKEYS.setdefault(host(_u), set()).add(_k)
for _k, _v in S.items():
    if host(_v.get("url")):
        HOSTKEYS.setdefault(host(_v["url"]), set()).add(_k)
TRIAGE = {
 "grangepark": ("shared_alias", "recipe skipped on purpose: bulletin harvested once under edenmore (ok, same file)"),
 "stmarys": ("shared_alias", "harvested once under stnicholas (ok)"),
 "streete": ("shared_alias", "shared Rathowen/Streete PDF, harvested under rathowen (ok)"),
 "sallins": ("shared_alias", "same Naas PDF, harvested under naas (ok)"),
 "caheragh": ("shared_alias", "Bantry Family of Parishes PDF, harvested under bantry (ok)"),
 "monkstown-cork": ("shared_alias", "ourparish.ie family file harvested once under carrigaline (ok); no recipe by design"),
 "castlehavenmyross": ("shared_alias", "westcorkparishes.ie family file harvested under aughadown (ok); a test bans a recipe for this key"),
 "blackpooltheglenballyvolane": ("shared_alias", "corkcathedralfop.ie page harvested under thecathedral; candidate is the 6 Dec file, not 13 Dec"),
 "baldoyleparish": ("duplicate_key", "recipe says duplicate of baldoyle; not in parish_status"),
 "ballinteerparish": ("duplicate_key", "duplicate of ballinteer (ok)"),
 "parishofroslea": ("duplicate_key", "duplicate of roslea (ok)"),
 "johnstownossory": ("wrong_parish", "johnstownkillineyparish.ie is Johnstown-Killiney (Dublin), key johnstownkilliney is ok with this exact file"),
 "kilmoreparish": ("wrong_parish", "kilmoreparish.com/newsletter is Kilmore in Ferns (key kilmoreferns, ok), not Kilmore-Ballinagh (Kilmore diocese)"),
 "kilmoreerris": ("already_ok_other_key", "mayo.ie Belmullet-13-12-2026.pdf is key belmullet (ok); whether Kilmore Erris is a separate bulletin needs a human"),
 "dungarvan": ("wrong_document", "Faith-at-Home family sheet; recipe notes say it is not the parish bulletin"),
 "clontarfstanthonys": ("needs_human", "candidate is a thumbnail JPEG under newsletter-thumbnails/, not the newsletter"),
 "castlerea": ("needs_human", "image-only (scaled JPEG), no masthead check; recipe is a diocese-card placeholder"),
 "drumcliffe": ("needs_human", "weekly sheet is an image; recipe skips png and the 13 Dec file is a .png"),
 "stmarysdrogheda": ("needs_human", "recipe already predicts /2026/12/a3-bulletin-DD.MM.YYYY.pdf; harvest rejected it as dated 2020-12-13 (printed-year typo?) - look at the file"),
 "booterstown": ("recipe_already_uses_source", "wp-json media pick of hashed bp-*.pdf; harvest picked the 1 Dec file; timing or ordering, needs a live look"),
 "saggart": ("recipe_already_uses_source", "recipe scrapes srbnparishes.ie; 13 Dec file posted after harvest picked 6 Dec; late pickup / next Sunday covers it"),
 "glasnevin": ("needs_human", "recipe already wp_json_newest_media, worked 6 Dec, failed this week on timeout; candidate is on /about-us/parish-newsletter/"),
 "crossmolina": ("needs_human", "pinned predicted recipe contradicts its own do_not; own site bot-blocks; candidate is on churchtv.ie (shared host)"),
 "dundrum-and-tyrella-parish-dundrum": ("needs_human", "MCN church 465 file; ledger bytes equal other MCN churches (757719), identity unproven"),
 "laraghkilmore": ("needs_human", "held 13/12 (wrong 2023 file); a test requires skip=true; needs a test harvest before release"),
 "sruleen": ("draft_committed", "link_only placeholder -> weekly listing scrape; proof pack sruleen.md"),
 "rathfarnham": ("draft_committed", "link_only placeholder -> weekly listing scrape; proof pack rathfarnham.md"),
}
OK = ("candidate_verified_masthead", "candidate_verified_bytes_and_link_date")
cols = ["parish", "name", "diocese", "outcome_now", "category", "error", "recipe_exists", "recipe_playbook",
        "recipe_skip", "recipe_start_url", "recipe_uses_candidate_host", "recipe_uses_candidate_page",
        "verdict", "issue_date", "masthead_verified", "bytes", "file_kind", "found_by", "candidate_found_on",
        "candidate_document_url", "probe_reason", "not_ok_and_strong", "recipe_reason", "held", "other_keys_on_same_host", "same_file_ok_under", "triage", "triage_reason"]
out = []
for r in d["rows"]:
    if r["verdict"] not in OK:
        continue
    k = r.get("parish")
    st = S.get(k or "", {})
    f, rec = R.get(k or "", (None, {}))
    urls = [rec.get("start_url", "")] + [s.get("url", "") for s in rec.get("steps", []) if isinstance(s, dict)] \
        + list(rec.get("fallback_document_urls") or [])
    urls = [u for u in urls if u]
    hosts = {host(u) for u in urls}
    pages = {u.split("#")[0].rstrip("/") for u in urls}
    fo = (r.get("found_on") or "").split("#")[0].rstrip("/")
    skip = bool(rec.get("skip") or rec.get("placeholder") or rec.get("status") in ("dead", "inactive"))
    strong = (r["verdict"] == "candidate_verified_masthead" and r.get("issue_date") == "2026-12-13") or \
             (r["verdict"] == "candidate_verified_bytes_and_link_date" and r.get("issue_date") == "2026-12-13")
    out.append({
        "parish": k or "", "name": r.get("name"), "diocese": st.get("diocese") or (f.split("/")[2] if f else ""),
        "outcome_now": st.get("outcome", "NOT_IN_STATUS" if k else "UNMATCHED_LEAD"),
        "category": st.get("category", ""), "error": (st.get("error") or "")[:120],
        "recipe_exists": bool(f), "recipe_playbook": rec.get("playbook_type", ""),
        "recipe_skip": skip, "recipe_start_url": rec.get("start_url", ""),
        "recipe_uses_candidate_host": host(r["document_url"]) in hosts or host(r.get("found_on")) in hosts,
        "recipe_uses_candidate_page": bool(fo and fo in pages),
        "verdict": r["verdict"], "issue_date": r.get("issue_date"), "masthead_verified": r.get("masthead_verified"),
        "bytes": r.get("bytes"), "file_kind": r.get("file_kind"), "found_by": r.get("found_by", ""),
        "candidate_found_on": r.get("found_on", r.get("seed", "")), "candidate_document_url": r["document_url"],
        "probe_reason": r.get("reason"),
        "not_ok_and_strong": strong and st.get("outcome") not in (None, "ok"),
        "recipe_reason": (rec.get("reason") or "")[:160],
        "held": str(rec.get("reason") or "").lower().startswith("held"),
        "other_keys_on_same_host": " ".join(sorted(f"{o}:{S.get(o,{}).get('outcome','?')}" for o in HOSTKEYS.get(host(r["document_url"]), ()) if o != k))[:200],
        "same_file_ok_under": " ".join(sorted(o for o, v in S.items() if o != k and v.get("outcome") == "ok" and (v.get("url") or "").split("#")[0] == r["document_url"].split("#")[0])),
    })
    t = TRIAGE.get(k or "", ("", ""))
    if st.get("outcome") == "ok":
        t = ("already_ok", "")
    elif not k:
        t = ("needs_human", "no parish key; MCN church page (cloudfront). Several MCN files share bytes, identity unproven")
    out[-1]["triage"], out[-1]["triage_reason"] = t
with open("audit/hunt-1215/candidates.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(out)
import collections
print(len(out), collections.Counter(o["outcome_now"] for o in out))
print(collections.Counter(o["triage"] for o in out))
print("not ok & strong", sum(o["not_ok_and_strong"] for o in out))
print("uses host among not-ok", collections.Counter((o["recipe_uses_candidate_host"], o["recipe_uses_candidate_page"]) for o in out if o["outcome_now"]!="ok"))
