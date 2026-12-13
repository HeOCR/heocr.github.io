"""Build the open leaderboard: open-leaderboard.html and open-leaderboard-submit.html (Hebrew at the root, English under en/).

    python3 scripts/build_open_leaderboard.py --submit-only   # writes the bilingual submission guide without results data
    python3 scripts/build_open_leaderboard.py --sha256 HEX    # writes the pages from open-leaderboard/results.json (real, signed data)
    python3 scripts/build_open_leaderboard.py --preview DIR --data FILE   # writes into DIR, for example data, never into the site

The page is static: the table is rendered here in full, and heocr-leaderboard.js only sorts, filters and folds. The data file's rows are
real results (eval decides the sets and signs; scorer supplies the first rows); a file marked "example": true is refused for the site.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from math import isfinite

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402
from openlb import EXTERNAL, OTHER_READERS, PUBLISHED, SUBMIT, T, esc  # noqa: E402

# Sets whose terms do not allow sending images to a third-party API: hosted readers are not run on them.
LOCAL_ONLY = {"metatr"}
from openlb_published import UNMEASURED, VIEWS, external_readers, registered_readers  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "open-leaderboard" / "results.json"
OUTPUT = {"he": "open-leaderboard.html", "en": "en/open-leaderboard.html"}
OUTPUT_SUBMIT = {"he": "open-leaderboard-submit.html", "en": "en/open-leaderboard-submit.html"}
SUBMISSIONS = "https://github.com/HeOCR/open-leaderboard-public/blob/main/"
# Display license corrections for exact measured model versions in published results.
RESTRICTED_WEIGHTS = {
    "surya-2-5": (
        "Modified AI Pubs Open RAIL-M",
        "https://huggingface.co/datalab-to/surya-ocr-2.5-gguf/blob/bb8e8dc4ee1dd3609bf31b3f738d70589ffb7ec2/LICENSE",
    ),
}
SCORER = "https://github.com/HeOCR/heocr-bench"
SCORER_COMMIT = "830bd1e314f165cf034db15871a39c61db5e52f5"
DATASET = "https://huggingface.co/datasets/HeOCR/p-mod-open-v0/tree/8a333595aa86eada04af089845347b28134fd31b"
INSTALL_COMMAND = f"python -m pip install 'heocr-bench @ git+{SCORER}.git@{SCORER_COMMIT}'"
SCORE_COMMAND = r"""python -m openlb.public_results score \
  --set p-mod-open-v0 --preds ../reader-output \
  --type open --run local --trained unknown \
  --settings 'REPRODUCTION_COMMAND_AND_SETTINGS' \
  --by 'PUBLIC_NAME' --cc0"""
CHECK_COMMAND = "python -m openlb.public_results check submissions/SET/SYSTEM-VERSION.json"
CATALOG_PATH = ROOT / "open-leaderboard" / "external-sets.json"
REFERENCE_PATH = ROOT / "open-leaderboard" / "published-heocr.json"
CATALOG = {}
D = SETS = RANKED = ACTIVE = SYS = BEST = None


def add_catalog(data):
    """Join the intake catalog to published scores without changing the release JSON."""
    published = {entry["k"]: entry for entry in data["sets"]}
    sets = [entry for entry in data["sets"] if entry["k"] not in CATALOG]
    if any("script_type" in entry for entry in sets):
        raise ValueError("Published external set is missing from the intake catalog")
    for key, pin in CATALOG.items():
        entry = {"k": key, "id": pin["display_id"], "en": pin["en"], "he": pin["he"],
                 "release": pin["dataset_revision"], "metric": pin["metric"], "script_type": pin["script_type"]}
        if key in published and published[key] != entry:
            raise ValueError(f"Published set identity differs from the catalog: {key}")
        for row in data["systems"]:
            value = row["scores"].get(key)
            if value is None:
                continue
            if pin["approved"] is not True:
                raise ValueError(f"Published score for a set pending approval: {key}")
            if key not in published:
                raise ValueError(f"No published set identity for {key}")
            proof = row.get("provenance", {}).get(key, {})
            fields = ("dataset_revision", "manifest_sha256", "bench_commit", "scorer_version",
                      "headline_view", "carriers")
            if any(proof.get(field) != pin[field] for field in fields):
                raise ValueError(f"Published score pins differ from the catalog: {key}")
            if pin["metric"] == "test_pass":
                passed, denominator = proof.get("passed"), pin["tests"]
                if type(passed) is not int or not 0 <= passed <= denominator:
                    raise ValueError(f"Invalid passed count: {key}")
                numerator = denominator - passed
                valid = proof.get("tests") == denominator
            else:
                numerator, denominator = proof.get("edits"), pin["chars"]
                valid = proof.get("chars") == denominator and type(numerator) is int and numerator >= 0
            if not valid or value != 100 * numerator / denominator:
                raise ValueError(f"Published score differs from its counts: {key}")
            owner = proof.get("owner_metric")
            if pin["owner_metric"]:
                if (not isinstance(owner, dict) or owner.get("name") != pin["owner_metric"]
                        or type(owner.get("value")) not in (int, float)
                        or not isfinite(owner["value"]) or owner["value"] < 0):
                    raise ValueError(f"Invalid owner metric: {key}")
            elif owner is not None:
                raise ValueError(f"Unexpected owner metric: {key}")
        entry["soon"] = pin["approved"] is not True
        sets.append(entry)
    return {**data, "sets": sets}


def overlap_notes(x: dict) -> dict:
    """Training-overlap notes of HeOCR's own release, from the published external figures: {set key: {he, en}}."""
    if not x.get("ours") or not REFERENCE_PATH.exists():
        return {}
    published = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))
    if published.get("version") != x["version"]:
        return {}
    return {k: row["overlap"] for k, row in published["rows"].items() if "overlap" in row}


def trained_on(x: dict, k: str) -> bool:
    return (x.get("trained") or {}).get(k) == "yes"


def latest_own(systems, ranked_keys):
    """Select one released HeOCR system with defaults and a measured score."""
    # Keep the primary public score visible until the new version is measured on it.
    eligible_sets = {"p-mod-open-v0"} if "p-mod-open-v0" in ranked_keys else ranked_keys
    releases = [
        row for row in systems
        if row.get("ours") and re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", row["version"])
        and re.search(r"(?<![\w-])default(?:s| (?:auto )?(?:mode|settings))\b",
                      row.get("settings", ""), re.IGNORECASE)
        and any(row["scores"].get(key) is not None for key in eligible_sets)
    ]
    newest = max(releases, key=lambda row: tuple(map(int, row["version"].split("."))), default=None)
    return [row for row in systems if not row.get("ours") or row is newest]


def prepare(data: dict) -> None:
    """Rank within each set, then average a system’s ranks across at least two independent sets."""
    global D, SETS, RANKED, ACTIVE, SYS, BEST
    D, SETS = data, list(data["sets"])
    RANKED = [s for s in SETS if not s.get("soon")]
    SYS = latest_own(data["systems"], {s["k"] for s in RANKED})
    ACTIVE = [s for s in RANKED if any(x["scores"].get(s["k"]) is not None for x in SYS)]
    # METATR is a subset of CHURRO. Give it a per-set rank, without a second vote in average rank.
    average_sets = {s["k"] for s in ACTIVE} - {"metatr"}
    for x in SYS:
        for s in RANKED:
            if x["scores"].get(s["k"]) is not None and (x.get("trained") or {}).get(s["k"]) not in ("yes", "no", "unknown"):
                raise ValueError(f"Missing or invalid training declaration for {s['k']}")
        x["ranks"] = {}
    for s in RANKED:
        vals = sorted((x["scores"].get(s["k"]), x["id"]) for x in SYS if x["scores"].get(s["k"]) is not None and not trained_on(x, s["k"]))
        for x in SYS:
            v = x["scores"].get(s["k"])
            if v is None or trained_on(x, s["k"]):
                continue                      # training disclosure controls rank on this set
            less = sum(1 for w, _ in vals if w < v)
            same = sum(1 for w, _ in vals if w == v)
            x.setdefault("ranks", {})[s["k"]] = less + (same + 1) / 2
    for x in SYS:
        r = [rank for key, rank in x["ranks"].items() if key in average_sets]
        x["avg"] = round(sum(r) / len(r), 2) if len(r) >= 2 else None
    if default_set() is not None:
        key = default_set()["k"]
        SYS.sort(key=lambda x: (x["scores"].get(key) is None, trained_on(x, key), x["scores"].get(key) or 0))
    else:
        SYS.sort(key=lambda x: (x["avg"] is None, x["avg"] if x["avg"] is not None else 0))
    BEST = {s["k"]: min((x["scores"][s["k"]] for x in SYS if x["scores"].get(s["k"]) is not None and not trained_on(x, s["k"])), default=None) for s in RANKED}



def multi_rank():
    return sum(s["k"] != "metatr" for s in ACTIVE) >= 2


def default_set():
    if multi_rank() or not ACTIVE:
        return None
    return next((s for s in ACTIVE if s["k"] != "metatr"), ACTIVE[0])


def verified(x):
    dates = []
    for s in RANKED:
        key = s["k"]
        if x["scores"].get(key) is not None:
            proof = x.get("provenance", {}).get(key, {})
            dates.append(proof.get("verified") if key in CATALOG else x["verified"])
    return max(dates) if dates and all(dates) else None


SORT_AR = '<svg class="ar" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 2v8M2.5 6.5L6 10l3.5-3.5"/></svg>'
CHECK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8"/></svg>'
NOTE_ICO = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 3h12v10l-4 4H4z"/><path d="M12 17v-4h4M7 7h6M7 10h4"/></svg>'
INFO = '<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7.5"/><path d="M10 9v5M10 6.2v.3"/></svg>'


def fdate(d): y, m, dd = d.split("-"); return f"{dd}.{m}.{y}"
def fsize(p):
    if p is None: return None
    return f"{p/1e9:g}B" if p >= 1e9 else f"{p/1e6:g}M"
def pct(v): return f"{v:.1f}%"


def table(l):
    t = T[l]
    multi = multi_rank()
    head = [f'<th class="lb-pos" scope="col" role="columnheader"><span class="benchmark-sr-only">{t["pos"]}</span>#</th>',
            f'<th class="lb-sys" scope="col" role="columnheader">{t["system"]}</th>']
    if multi:
        head.append(f'<th scope="col" role="columnheader" data-k="avg" aria-sort="ascending"><button class="lb-sort" type="button">{t["avg"]}{SORT_AR}</button></th>')
    for s in SETS:
        sub = esc(s.get(l + "_sub") or s["id"])
        if s["k"] in CATALOG:
            sub = external_metric(l, CATALOG[s["k"]])
        if s["k"] in LOCAL_ONLY:
            sub += f' · {EXTERNAL[l]["local_only"]}'
        label = esc(s[l])
        if s.get("soon"):
            status = EXTERNAL[l]["pending"]
            if s["k"] in UNMEASURED:
                script = EXTERNAL[l][s["script_type"]]
                status += f' · {script} · {EXTERNAL[l]["unmeasured"]}'
            head.append(f'<th scope="col" role="columnheader" class="lb-soon">{label}<small>{status}</small></th>')
        else:
            sorted_column = ' aria-sort="ascending"' if s == default_set() else ""
            head.append(f'<th scope="col" role="columnheader" data-k="{s["k"]}" data-set{sorted_column}><button class="lb-sort" type="button"><span>{label}<small>{sub}</small></span>{SORT_AR}</button></th>')
    head += [f'<th scope="col" role="columnheader" data-k="size" data-first="desc"><button class="lb-sort" type="button">{t["size"]}{SORT_AR}</button></th>',
             f'<th scope="col" role="columnheader" data-k="date" data-first="desc"><button class="lb-sort" type="button">{t["date"]}{SORT_AR}</button></th>']
    rows = []
    pos, last = 0, None
    for i, x in enumerate(SYS):
        if x["avg"] is None or x["avg"] != last: pos = i + 1
        last = x["avg"]
        weights_license = RESTRICTED_WEIGHTS.get(x["id"])
        row_type = "restricted" if weights_license else x["type"]
        tags = f'<span class="reader-access{" reader-access-open" if row_type == "open" else ""}{" reader-access-free-closed" if row_type == "free-closed" else ""}">{t["type"][row_type]}</span><span class="lb-run">{t["run"][x["run"]]}</span>'
        measured = measurement_label(l, x)
        if measured:
            css = "lb-ours" if x.get("ours") else "lb-run"
            tags += f'<span class="{css}">{measured}</span>'
        vdate = verified(x)
        if vdate: tags += f'<span class="lb-ok" title="{t["legend_ok"]}">{CHECK}{t["verified_word"]}</span>'
        elif not measured: tags += f'<span class="lb-self">{t["self_reported"]}</span>'   # a row HeOCR ran is not self-reported
        nid = "n-" + l + "-" + re.sub(r"[^A-Za-z0-9_-]", "-", str(x["id"]))
        name = f'{esc(x["name"])} {esc(x["version"])}'
        single_rank = x["ranks"].get(default_set()["k"]) if default_set() else None
        shown_rank = pos if multi and x["avg"] is not None else single_rank
        cells = [f'<td class="lb-pos{" top" if shown_rank is not None and shown_rank <= 3 else ""}" role="cell"><span>{f"{shown_rank:g}" if shown_rank is not None else "–"}</span></td>',
                 f'<th class="lb-sys" scope="row" role="rowheader"><div class="lb-sysrow"><div><span class="lb-name" dir="ltr">{esc(x["name"])} <span class="lb-ver">{esc(x["version"])}</span></span>'
                 f'<div class="lb-tags">{tags}</div></div><button class="lb-notes-btn" type="button" hidden aria-expanded="true" aria-controls="{nid}" aria-label="{t["notes_for"].format(name=name)}" title="{t["notes_for"].format(name=name)}">{NOTE_ICO}</button></div></th>',
                 ]
        if multi:
            cells.append(f'<td class="num lb-avg" role="cell" data-k="avg" data-v="{x["avg"] if x["avg"] is not None else ""}" data-label="{t["avg"]}"' + (f' title="{t["unranked"]}"' if x["avg"] is None else "") + f'>{("%.1f" % x["avg"]) if x["avg"] is not None else "<span class=lb-none>–</span>"}</td>')
        for s in SETS:
            if s.get("soon"):
                cells.append(f'<td class="lb-soon" role="cell" aria-label="{esc(s[l])} · {EXTERNAL[l]["pending"]}">·</td>'); continue
            v = x["scores"].get(s["k"])
            lab = s.get(l + "_short") or s[l]
            if v is None and s["k"] in LOCAL_ONLY and x["run"] == "cloud":
                why = EXTERNAL[l]["local_only_cell"]
                cells.append(f'<td class="num lb-set" role="cell" data-k="{s["k"]}" data-v="" data-label="{esc(lab)}"><span class="lb-none" title="{why}">—</span><span class="benchmark-sr-only">{why}</span></td>')
            elif v is None:
                cells.append(f'<td class="num lb-set" role="cell" data-k="{s["k"]}" data-v="" data-label="{esc(lab)}"><span class="lb-none" title="{t["legend_none"]}">—</span><span class="benchmark-sr-only">{t["legend_none"]}</span></td>')
            else:
                declaration = x["trained"][s["k"]]
                flagged = declaration == "yes"
                best = v == BEST[s["k"]] and not flagged
                owner = owner_display(l, x, s["k"])
                note = overlap_notes(x).get(s["k"])
                mark = f'<sup class="lb-ov" title="{esc(note[l])}">*</sup>' if note else ""
                cells.append(f'<td class="num lb-set" role="cell" data-k="{s["k"]}" data-v="{v}" data-trained="{declaration}" data-eligible="{str(not flagged).lower()}" data-label="{esc(lab)}"><span class="lb-v{" benchmark-best" if best else ""}"><bdi dir="ltr">{pct(v)}</bdi>'
                             + (f'<span class="benchmark-sr-only"> ({t["best"]})</span>' if best else "")
                             + (f'<span class="lb-flag" title="{t["trained_flag_title"]}">{t["trained_flag"]}</span>' if flagged else "") + f'{mark}</span>{owner}</td>')   # "training unknown" is not shown (Shay, 2026-12-09)
        sz = fsize(x["params"])
        cells.append(f'<td class="num lb-meta" role="cell" data-k="size" data-v="{x["params"] or ""}" data-label="{t["size"]}">' + (f'<bdi dir="ltr">{sz}</bdi>' if sz else f'<span title="{t["nosize"]}">—</span>') + '</td>')
        cells.append(f'<td class="num lb-meta" role="cell" data-k="date" data-v="{x["date"].replace("-", "")}" data-label="{t["date"]}"><bdi dir="ltr">{fdate(x["date"])}</bdi></td>')
        trained = "<br>".join(f'{esc(s[l])}: {t["trained"][d]}' for s in RANKED if x["scores"].get(s["k"]) is not None
                              and (d := (x.get("trained") or {}).get(s["k"], "unknown")) != "unknown")      # only a declared yes or no is shown
        links = []
        for s in RANKED:
            path = x.get("provenance", {}).get(s["k"], {}).get("submission", "")
            if isinstance(path, str) and re.fullmatch(r"submissions/[a-z0-9-]+/[a-z0-9א-ת-]+\.json", path):
                label = esc(s["id"])
                links.append(f'<a href="{SUBMISSIONS}{esc(path)}"><bdi>{label}</bdi></a>')
        source = f'<dt>{OTHER_READERS[l]["source"]}</dt><dd>{" · ".join(links)}</dd>' if links else ""
        if weights_license:
            license_name, license_url = weights_license
            source += f'<dt>{t["n_weights_license"]}</dt><dd><a href="{esc(license_url)}"><bdi>{esc(license_name)}</bdi></a></dd>'
        files_url = x.get("files_url")
        files = f'<dt>{t["n_files"]}</dt><dd><a href="{esc(files_url)}" dir="ltr">{t["files"]}</a></dd>' if files_url else ""       # each row's outputs are linked only when the row has a URL
        references = published_reference(l) if x.get("ours") else ""
        shown_overlap = [(s, n) for s in RANKED if x["scores"].get(s["k"]) is not None and (n := overlap_notes(x).get(s["k"]))]
        overlap = (f'<dt>{t["n_overlap"]}</dt><dd>' + "<br>".join(f'* {esc(s[l])}: {esc(n[l])}' for s, n in shown_overlap) + '</dd>') if shown_overlap else ""
        cell_notes = [(s, n) for s in RANKED if x["scores"].get(s["k"]) is not None
                      and isinstance(n := x.get("provenance", {}).get(s["k"], {}).get("note"), dict) and n.get(l)]
        overlap += (f'<dt>{t["n_cell_notes"]}</dt><dd>' + "<br>".join(f'{esc(s[l])}: {esc(n[l])}' for s, n in cell_notes) + '</dd>') if cell_notes else ""   # maintainer's factual note on one cell
        status = t["n_verified_yes"].format(d=fdate(vdate)) if vdate else measured or t["self_reported_long"]
        note = (f'<dl class="lb-note"><dt>{t["n_settings"]}</dt><dd dir="auto">{esc(x["settings"])}</dd><dt>{t["n_by"]}</dt><dd dir="auto">{esc(x["by"])}</dd>'
                f'<dt>{t["n_date"]}</dt><dd><bdi dir="ltr">{fdate(x["date"])}</bdi></dd><dt>{t["n_verified"]}</dt><dd>{status}</dd>'
                + (f'<dt>{t["n_trained"]}</dt><dd>{trained}</dd>' if trained else "") + overlap + f'{source}{files}{references}</dl>')
        ncols = 2 + int(multi) + len(SETS) + 2
        rows.append(f'<tbody class="lb-entry" role="rowgroup" data-type="{row_type}" data-run="{x["run"]}"><tr class="lb-row" role="row">{"".join(cells)}</tr>'
                    f'<tr class="lb-note-row" role="row" id="{nid}"><td colspan="{ncols}" role="cell">{note}</td></tr></tbody>')
    opts = ([("avg", t["avg"])] if multi else []) + [(s["k"], s[l] + (f' ({s.get(l + "_sub")})' if s.get(l + "_sub") else "")) for s in RANKED] + [("size:desc", t["size"]), ("date:desc", t["date"])]
    controls = (f'<div class="lb-controls" data-js hidden><fieldset class="lb-filters"><legend>{t["filters"]}</legend>'
                f'<button type="button" class="lb-chipbtn" data-filter="open" aria-pressed="false">{t["f_open"]}</button>'
                f'<button type="button" class="lb-chipbtn" data-filter="local" aria-pressed="false">{t["f_local"]}</button>'
                f'<button type="button" class="lb-chipbtn" data-filter="nopaid" aria-pressed="false">{t["f_nopaid"]}</button></fieldset>'
                f'<label class="lb-sortsel">{t["sortby"]} <select id="lb-sortsel">' + "".join(f'<option value="{k}">{v}</option>' for k, v in opts) + '</select></label>'
                f'<span class="lb-count" data-tpl="{t["count"]}">{t["count"].format(n=len(SYS), t=len(SYS))}</span><span class="lb-live benchmark-sr-only" aria-live="polite"></span></div>')
    legend = (f'<p class="lb-legend"><span><span class="benchmark-best" aria-hidden="true">X.X%</span>{t["legend_best"]}</span><span class="lb-ok">{CHECK}{t["verified_word"]}</span><span>{t["legend_ok"]}</span>'
              f'<span><span class="lb-none">—</span>{t["legend_none"]}</span>'
              + (f'<span><sup class="lb-ov">*</sup>{t["legend_overlap"]}</span>' if any(x["scores"].get(k) is not None for x in SYS for k in overlap_notes(x)) else '') + (f'<span>{t["legend_avg"]}</span>' if multi else '') + '</p>')
    line_sets = [s for s in RANKED if s.get("measure") == "line"]
    metric = (t["metric"] if multi else t["metric_single"]) + "".join(" " + t["metric_line"].format(s=esc(s[l])) for s in line_sets)
    if any(s["k"] in CATALOG for s in SETS):
        metric = EXTERNAL[l]["rank_metric"] + (" " + EXTERNAL[l]["average"] if multi else "")
    return (controls + f'<p class="lb-metric">{metric}</p>'
            + f'<div class="lb-tablewrap" role="region" aria-labelledby="lb-cap" tabindex="0"><table class="lb-table" role="table"><caption id="lb-cap" class="benchmark-sr-only">{EXTERNAL[l]["caption"] if CATALOG else t["caption"] if multi else t["caption_single"]}</caption>'
            + f'<thead role="rowgroup"><tr role="row">{"".join(head)}</tr></thead>{"".join(rows)}</table></div>' + legend + provenance(l))


def provenance(l):
    """The script version, each set's release, the attributions, and the history (eval's rules, section 4 and 5)."""
    t = T[l]
    bits = []
    if not D.get("example"):
        sc = D["script"]
        bits.append(t["prov_script"].format(v=esc(sc["version"]), sha=esc(sc["sha256"])))
    bits += [t["prov_set"].format(s=esc(s[l]), r=esc(s["release"])) for s in RANKED]
    out = f'<p class="lb-prov">{" · ".join(bits)}</p>'
    for s in RANKED:
        if s.get("attribution"):
            out += f'<p class="lb-prov">{esc(s["attribution"])}</p>'
    out += f'<p class="lb-prov">{t["outputs_cc0"]} <a href="#history">{t["history_link"]}</a></p>'
    hist = D.get("history") or []
    rows = "".join(f'<li><span dir="auto">{esc(h["name"])}</span> · <bdi dir="ltr">{fdate(h["date"])}</bdi> · {esc(h["reason"])}</li>' for h in hist)
    out += f'<section id="history" class="lb-history"><h2>{t["history_h"]}</h2>' + (f"<ul>{rows}</ul>" if rows else f'<p>{t["history_none"]}</p>') + '</section>'
    return out


def main_board(l, root):
    t = T[l]
    ranked = [x for x in SYS if x["avg"] is not None]
    lead = ranked[0] if ranked else None
    nver = sum(1 for x in SYS if verified(x))
    lead_status = (measurement_label(l, lead) or (t["verified_word"] if verified(lead) else t["self_reported"])) if lead else ""
    leader = (f'<div class="lb-leader"><span class="k">{t["leader_k"]}</span><span class="who"><span class="num1">1</span><span dir="ltr">{esc(lead["name"])} <span class="v">{esc(lead["version"])}</span></span></span>'
              f'<span class="sub">{t["leader_sub"].format(a="<b>%.1f</b>" % lead["avg"], v=lead_status)}</span></div>') if lead else ""
    references = (f'<a class="lb-textlink" href="#published-readers">{EXTERNAL[l]["figures"]}</a>'
                  if CATALOG and not D.get("example") else "")
    single = default_set()
    default_sort = "avg" if multi_rank() else single["k"] if single else ""
    return f'''<main id="main" class="lb" data-best-label="{t["best"]}" data-default-sort="{esc(default_sort)}">
<div class="lb-band"><div class="wrap page-head">
<p class="lb-kicker">{t["kicker"]}</p>
<div class="lb-head-grid"><div>
<h1><span class="bb" data-tag="{t["tag"]}">{t["title"]}</span></h1>
<p class="lede">{t["lede"]}</p>
<div class="lb-actions"><a class="btn primary" href="open-leaderboard-submit.html">{t["submit"]}</a><a class="btn" href="open-leaderboard-submit.html#step-1">{t["getsets"]}</a><a class="lb-textlink" href="open-leaderboard-submit.html#step-2">{t["format"]}</a>{references}</div>
</div>
<div>{leader}<p class="lb-stats"><span>{t["stats"].format(n=len(SYS), v=nver, d=fdate(D["updated"]))}</span></p></div>
</div>
<p class="lb-caveat">{INFO}<span>{t["caveat"]}</span></p>
</div></div>
<div class="wrap">
{f'<p class="lb-example">{t["example"]}</p>' if D.get("example") else ""}
{table(l)}
{published_comparisons(l)}
{external_sets(l)}
<div class="lb-bottom"><p>{t["bottom"]}<span class="sub">{t["bottom_sub"]}</span></p><a class="btn primary" href="open-leaderboard-submit.html">{t["submit"]}</a></div>
</div>
</main>'''


def measurement_label(lang, row):
    if row.get("ours"):
        return T[lang]["ours_measured"]
    return OTHER_READERS[lang]["measured"] if row.get("run_by") == "heocr" else ""


def published_reference(lang):
    """Keep externally published figures in the single ranked HeOCR row’s notes."""
    if D.get("example") or not CATALOG:
        return ""
    published = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))
    t = PUBLISHED[lang]
    version = esc(published["version"])
    release = esc(published["release"])
    label = f'<a href="{release}"><bdi dir="ltr">heocr {version}</bdi></a>'
    units = EXTERNAL[lang]

    def cer(cell):
        lo, hi = cell["interval"]
        return f'<bdi dir="ltr">{cell["value"]:.2f}% [{lo:.2f}, {hi:.2f}]</bdi>'

    rows = []
    for key, entry in published["rows"].items():
        pin = CATALOG[key]
        link = f'benchmarks.html#external-{esc(entry["source"])}'
        size = f'{pin["carriers"]:,} {units[pin["unit"]]}'
        if "image_tests" in entry:
            images_passed, image_total = entry["image_tests"]
            pdfs_passed, pdf_total = entry["pdf_tests"]
            tests = image_total + pdf_total
            if tests != pin["tests"]:
                raise ValueError("Published OmniParse test count differs from the catalog")
            failures = tests - images_passed - pdfs_passed
            figure = f'{units["test_pass"]} <bdi dir="ltr">{failures}/{tests} ({100 * failures / tests:.2f}%)</bdi>'
            detail = t["omni"].format(images=f"{images_passed}/{image_total}", pdfs=f"{pdfs_passed}/{pdf_total}",
                                      version=esc(entry["output_version"]))
        else:
            figure = f'{t["cer"]} {cer(entry["cer"])}'
            detail = f'{t["owner"]} {cer(entry["owner_cer"])}'
            if "overlap" in entry:
                detail += f'<br>{esc(entry["overlap"][lang])}'
        rows.append(f'<li><a href="{link}">{esc(pin[lang])}</a> · {size} · {figure}<br>{detail}</li>')
    return (f'<dt>{t["heading"].format(system=label)}</dt>'
            f'<dd><p>{t["intro"]}</p><ul>{"".join(rows)}</ul></dd>')


def published_comparisons(lang):
    """Show the published comparison scopes alongside the submitted leaderboard."""
    if D.get("example") or not CATALOG:
        return ""
    t = OTHER_READERS[lang]

    def cer(cell):
        if cell is None or cell.get("not_shown"):
            return "—"
        formatted = f'{cell["value"]:.2f}%'
        if interval := cell.get("interval"):
            formatted += f" [{interval[0]:.2f}, {interval[1]:.2f}]"
        return f'<bdi dir="ltr">{formatted}</bdi>'

    def group(key, name, metrics, rows, note=""):
        columns = "".join(f'<th scope="col">{label}</th>' for label in (t["reader"], *metrics, t["measurement"]))
        return (f'<details><summary><bdi>{esc(name)}</bdi></summary>{note}'
                f'<div class="lb-dataset-scroll" role="region" aria-label="{esc(name)}" tabindex="0">'
                f'<table id="published-readers-{key}"><thead><tr>{columns}</tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div></details>')

    def measurement(source, reported=False):
        label = t["reported" if reported else "measured"]
        return f'{label} · <a href="{esc(source)}">{t["source"]}</a>'

    groups = []
    registered = []
    for reader, version, value, scope in registered_readers():
        scope_label = t["matched" if scope == 56 else "original"].format(n=scope)
        label = measurement("/leaderboard/results.json")
        registered.append(f'<tr><th scope="row"><bdi>{esc(reader)}</bdi><br><bdi>{esc(version)}</bdi></th>'
                          f'<td>{cer({"value": value})}</td><td>{label}<br>{scope_label}</td></tr>')
    groups.append(group("p-mod-open-v0", t["registered"], (t["cer"],), registered,
                        f'<p>{t["registered_scope"]}</p>'))

    for key, (card, records) in external_readers().items():
        pin = CATALOG.get(key)
        if not pin:
            continue
        omni = card == "omniparsebench"
        source = f"benchmarks.html#external-{card}"
        rows = []
        for row in records:
            name = row["name"][lang] if isinstance(row["name"], dict) else row["name"]
            label = measurement(source, reported=omni)
            if omni:
                passed, tests = row["score"]["count"]
                if tests != 18 or not 0 <= passed <= tests:
                    raise ValueError("The published OmniParse comparison must use 18 image tests")
                failed = tests - passed
                scores = (f'<td><bdi dir="ltr">{passed}/{tests}</bdi></td>'
                          f'<td><bdi dir="ltr">{failed}/{tests} ({100 * failed / tests:.2f}%)</bdi></td>')
                if row["detail"]:
                    label += f'<br>{t["omni_overlap"]}'
            else:
                scores = f'<td>{cer(row["score"])}</td><td>{cer(row["owner"])}</td>'
                if row["detail"]:
                    label += f'<br>{esc(row["detail"][lang])}'
            rows.append(f'<tr><th scope="row"><bdi>{esc(name)}</bdi></th>{scores}<td>{label}</td></tr>')
        note = t["omni_scope"] if omni else t["rescored"] if card in ("glotocr", "rivok") else ""
        metrics = (t["image_passes"], t["image_failures"]) if omni else (t["cer"], t["owner_cer"])
        groups.append(group(key, pin[lang], metrics, rows, f'<p>{note}</p>' if note else ""))

    return (f'<section class="lb-datasets lb-comparisons" aria-labelledby="published-readers">'
            f'<h2 id="published-readers">{t["heading"]}</h2><p>{t["intro"]}</p>{"".join(groups)}</section>')


def external_metric(lang, pin):
    return EXTERNAL[lang][pin["metric"]]


def owner_display(lang, row, key):
    owner = row.get("provenance", {}).get(key, {}).get("owner_metric")
    if owner is None:
        return ""
    names = {
        "dictarashi_letters_cer": "DictaRashi CER",
        "glotocr_cer_mean": "GlotOCR CER",
        "rivok_oldbooks_cer": "Rivok CER",
        "rivok_mixed_cer": "Rivok CER",
        "rivok_page_cer": "Rivok CER",
        "churro_nls_mean": "CHURRO NLS ↑",
    }
    return (f'<small class="lb-owner" title="{EXTERNAL[lang]["owner"]}"><bdi dir="ltr">'
            f'{esc(names.get(owner["name"], owner["name"]))} {owner["value"]:.2%}</bdi></small>')


def external_sets(lang, *, guide=False):
    if not CATALOG:
        return ""
    t = EXTERNAL[lang]
    columns = "".join(f'<th scope="col">{t[key]}</th>' for key in
                      ("set", "script", "units", "metric", "access", "figures", "status"))
    rows = []
    commands = []
    for key, pin in CATALOG.items():
        approved = pin["approved"] is True
        name = esc(pin[lang])
        source = esc(f'{pin["dataset"]}/tree/{pin["dataset_revision"]}')
        access = t["licence"].get(key, pin["licence"])
        if pin["access"] in ("gated", "user-download"):
            access += " " + t[pin["access"]]
        units = f'{pin["carriers"]} {t[pin["unit"]]}'
        if "tests" in pin:
            units += f' · {pin["tests"]} {t["tests"]}'
        figures = "—"
        if key in VIEWS:
            url = ("open-leaderboard.html" if guide else "") + f"#published-readers-{key}"
            figures = f'<a href="{url}">{t["view_figures"]}</a>'
        elif key in UNMEASURED:
            figures = t["unmeasured"]
        rows.append(f'<tr><th scope="row"><a href="{source}">{name}</a></th>'
                    f'<td>{t[pin["script_type"]]}</td><td>{units}</td><td>{external_metric(lang, pin)}</td>'
                    f'<td>{esc(access)}</td><td>{figures}</td><td>{t["approved" if approved else "pending"]}</td></tr>')
        if guide:
            extras = "external,omni" if pin["metric"] == "test_pass" else "external"
            install = f"python -m pip install 'heocr-bench[{extras}] @ git+{SCORER}.git@{pin['bench_commit']}'"
            local = " --data ../dataset" if pin["access"] != "upstream" else ""
            units_cmd = f"heocr-bench units --set {key}{local}"
            score = f"heocr-bench score --set {key} --preds ../reader-output{local}"
            if approved:
                score += "\n" + SCORE_COMMAND.replace("p-mod-open-v0", key + local)
            commands.append(f'<details><summary>{name}</summary>'
                            f'<p>{t["pin"]} <bdi dir="ltr">{esc(pin["manifest_sha256"])}</bdi></p>'
                            f'<pre class="lb-code" dir="ltr"><code>{esc(chr(10).join((install, units_cmd, score)))}</code></pre>'
                            '</details>')
    note = f'<p>{t["local"]}</p><p>{t["omni"]}</p>{"".join(commands)}' if guide else ""
    return (f'<section class="lb-datasets" aria-labelledby="external-sets"><h2 id="external-sets">{t["title"]}</h2>'
            f'<div class="lb-dataset-scroll" role="region" aria-labelledby="external-sets" tabindex="0">'
            f'<table><thead><tr>{columns}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
            f'<p class="lb-prov">{t["overlap"]}</p>{note}</section>')


def main_submit(lang):
    t = SUBMIT[lang]
    title = T[lang]
    install, result, open_pr = t["steps"]

    def command(text):
        return f'<pre class="lb-code" dir="ltr"><code>{esc(text)}</code></pre>'

    backlink = (f'<p class="lb-kicker"><a href="open-leaderboard.html">{t["back"]}</a></p>'
                if shell.OPEN_LB_LIVE else "")
    return f"""<main id="main" class="lb lb-submit">
<div class="lb-band"><div class="wrap page-head">
{backlink}
<h1><span class="bb" data-tag="{title["s_tag"]}">{title["s_title"]}</span></h1>
<p class="lb-caveat">{INFO}<span>{t["opening"]}</span></p>
<p class="lede">{t["intro"]}</p>
<div class="lb-actions"><a class="btn primary" href="{SUBMISSIONS}SUBMITTING.md">{t["guide"]}</a></div>
</div></div>
<div class="wrap">
{external_sets(lang, guide=True)}
<ol class="lb-steps">
<li id="step-1"><h2>{install}</h2><p>{t["install"]}</p>
<p>{t["version_note"]}</p>
<p>{t["mask_note"]}</p>
{command(INSTALL_COMMAND)}
<div class="go"><a href="{DATASET}">{t["dataset_link"]}</a></div></li>
<li id="step-2"><h2>{result}</h2><p>{t["prepare"]}</p>
<p><a href="{SCORER}#install-and-score">{t["scorer"]}</a></p><p>{t["score"]}</p>
{command(SCORE_COMMAND)}<p>{t["result"]}</p></li>
<li id="step-3"><h2>{open_pr}</h2><p>{t["check"]}</p>
{command(CHECK_COMMAND)}<p>{t["pr"]}</p><p>{t["review"]} {t["self_reported"]}</p></li>
</ol>
<p class="lb-caveat">{INFO}<span>{t["held"]}</span></p>
</div>
</main>"""


def page(lang: str, key: str, title: str, desc: str, main: str) -> str:
    p = shell.prefix(lang)
    head = shell.head(lang, esc(title), esc(desc), key)
    style = f'<link rel="stylesheet" href="{p}{shell._versioned("open-leaderboard-sets.css")}">'
    head = head.replace("</head>", style + "\n</head>", 1)
    board = key == "open_lb"
    script = f'<script src="{p}{shell._versioned("heocr-leaderboard.js")}"></script>\n' if board else ""
    return (head + shell.header(lang, key) + main + "\n"
            + shell.footer(['<p><a href="./">HeOCR</a></p>'], lang, leaderboard=board)
            + script + shell.tail(lang))


def load_board(a):
    if not a.data.is_file():
        sys.exit(f"build_open_leaderboard: {a.data} does not exist: the board is built only from real, signed results")
    raw = a.data.read_bytes()
    data = json.loads(raw)
    if data.get("example") and not a.preview:
        sys.exit("build_open_leaderboard: example data is never written into the site (use --preview DIR)")
    if not a.preview and not shell.OPEN_LB_LIVE:
        sys.exit("build_open_leaderboard: publication is closed (use --preview DIR)")
    if not data.get("systems"):
        sys.exit("build_open_leaderboard: no systems in the data file")
    if a.sha256 is not None and hashlib.sha256(raw).hexdigest() != a.sha256:
        sys.exit("build_open_leaderboard: results JSON SHA-256 does not match")
    if not data.get("example"):
        if a.sha256 is None:
            sys.exit("build_open_leaderboard: --sha256 is required for release data")
        links = data.get("links") or {}
        missing = [k for k in ("sets", "zenodo", "score") if not links.get(k)]
        if not data.get("score_command"):
            missing.append("score_command")
        missing += [f"release identity for {s['k']}" for s in data["sets"] if not s.get("soon") and not (s.get("id") and s.get("release"))]
        if not re.fullmatch(r"[0-9a-f]{64}", str(data.get("script", {}).get("sha256", ""))):
            missing.append("scorer SHA-256")
        if missing:
            sys.exit("build_open_leaderboard: the data file lacks: " + ", ".join(missing))
    prepare(add_catalog(data))


def main():
    global CATALOG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--submit-only", action="store_true", help="build only the guide, with no leaderboard results")
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--preview", type=Path, help="write here instead of the site (needed for example data)")
    ap.add_argument("--sha256", help="expected SHA-256 of the results JSON (required for release data)")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = (a.preview or ROOT).resolve()
    if a.preview and out.is_relative_to(ROOT):
        sys.exit("build_open_leaderboard: write previews outside the site checkout")
    CATALOG = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    if not a.submit_only:
        load_board(a)

    stale = []
    for lang in shell.LANGS:
        t = T[lang]
        pages = [("open_lb_submit", OUTPUT_SUBMIT[lang], t["s_page_title"], SUBMIT[lang]["intro"], main_submit(lang))]
        if not a.submit_only:
            pages.insert(0, ("open_lb", OUTPUT[lang], t["page_title"], t["desc"], main_board(lang, shell.prefix(lang))))
        for key, name, title, desc, body in pages:
            text = page(lang, key, title, desc, body)
            path = out / name
            if a.check:
                if not path.is_file() or path.read_text(encoding="utf-8") != text:
                    stale.append(name)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    if stale:
        sys.exit("out of date: " + ", ".join(stale))


if __name__ == "__main__":
    main()
