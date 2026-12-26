"""Read only public release metadata. Never mirror free text or dataset rows into Pages."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request

HF = "https://huggingface.co/"
GH = "https://raw.githubusercontent.com/HeOCR/heocr/"
RULES = {
    "tables": ("pdf/ocrtables.py", "Rulings from pixels"),
    "forms": ("pdf/acroform.py", "widget values"),
    "fields": ("pdf/form_grid_rows.py", "repeated label and value geometry"),
    "marks": ("pdf/form_marks.py", "printed X marks"),
    "office": ("docx/reader.py", "WordprocessingML"),
    "pdf": ("pdf/reader.py", "text-layer"),
}

# The apps' merged commit for an engine version whose apps tag does not exist yet. Other versions read the tag.
APPS_COMMITS = {"0.4.27": "a5f292ae168bcce48bf4d10c044025e2bd77b30c"}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "HeOCR-Lab/1.0"})
    with urllib.request.urlopen(req, timeout=40) as response:
        return response.read().decode()


def field(text, pattern):
    found = re.search(pattern, text, re.I | re.M)
    if not found:
        raise ValueError(f"Public record changed, review parser for {pattern}")
    return found[1]


def count(text, pattern):
    return int(field(text, pattern).replace(",", ""))


def require(text, *markers):
    for marker in markers:
        if marker.lower() not in text.lower():
            raise ValueError(f"Missing public training record marker {marker}")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


REWRITTEN = {
    "c4376626813153a2b61ebbec8f60b3f14236a427": "cf599a26514a03d57f844448e1e17fc49b09fcfd",  # v2-p7, the training snapshot
    "70ebb7114c3513e162559a674485cc0a0a0a12b5": "7752750de350672b34a24c45fc77adda883937e3",  # v2-p6, same Vilna manifest bytes
}


def refresh(version, read=fetch):
    """Pin card revisions from the shipped registry, never a newer model with a similar name."""
    tag = "v" + version
    root = GH + tag + "/src/heocr/"
    registry = read(root + "models.py")
    pins = {}
    named = dict(re.findall(r'^(\w+) = "([a-f0-9]{40})"$', registry, re.M))
    for key, revision in re.findall(r"HeOCR/heocr-(reader-[\w-]+)/resolve/([a-f0-9]{40}|\{\w+\})/", registry):
        revision = named.get(revision.strip("{}"), revision)
        pins.setdefault(key, revision)  # the registry lists the shipped default first and any kept older version after it
    pins.update(re.findall(r'"heocr-(tess-\w+)",\s+"([a-f0-9]{40})"', registry))
    records, cards = {}, {}

    def card(key, repo, revision):
        if not re.fullmatch("[0-9a-f]{40}", revision):
            raise ValueError("Missing immutable model revision")
        raw = read(HF + repo + "/raw/" + revision + "/README.md")
        records[key] = {"repo": repo, "revision": revision, "sha256": digest(raw)}
        if key != "upstream":
            v = field(raw, r"^# [^\n]+? (v[\d.]+)(?: \([\w ]+\))?\s*$")
            if key in pins:
                require(registry, f'("heocr-{key}", "{v}"')
            records[key].update(version=v, licence=field(raw, r"^license: ([a-z0-9.-]+)$"))
        cards[key] = " ".join(raw.split())

    for key in (
        "reader-modern",
        "reader-print",
        "reader-pointed",
        "reader-handwriting",
        "tess-modern",
        "tess-oldprint",
        "tess-literature",
        "tess-pointed",
    ):
        card(key, "HeOCR/heocr-" + key, pins[key])
    repo = "HeOCR/heocr-reader-handwriting-mobile"
    card("reader-handwriting-mobile", repo, json.loads(read(HF + "api/models/" + repo))["sha"])
    repo = "HeOCR/heocr-reader-handwriting-nc"
    card("reader-handwriting-nc", repo, named["_NC_REVISION"])
    nc = cards["reader-handwriting-nc"]
    require(registry, f'HANDWRITING_NC_VERSION = "{records["reader-handwriting-nc"]["version"]}"')
    # The card counts the replay lines; the notice beside it names where they come from.
    notice = read(HF + repo + "/raw/" + named["_NC_REVISION"] + "/NOTICE.md")
    replay = field(nc, r"([\d,]+) replay lines")
    require(notice, "cyttic/diffusionpen-hebrew-handwriting", "MIT dataset card", f"selected {replay} screened lines")
    records["reader-handwriting-nc"]["notice_sha256"] = digest(notice)
    require(nc, "Based on", "fine-tuned the visual backbone", "Mishkefet-v1", "CC BY-NC-SA", "Non-commercial")
    card("upstream", field(nc, r"base_model: ([\w-]+/Mishkefet-v1)"), field(nc, r"Mishkefet-v1/tree/([a-f0-9]{40})"))
    # The phone readers share the engine's four printed models. Verify both mobile
    # conversions against the ONNX card, independently of the desktop engine pin.
    mobile = "https://raw.githubusercontent.com/HeOCR/heocr-desktop/" + APPS_COMMITS.get(version, tag) + "/"
    platform_pins = {}
    for platform in ("android", "ios"):
        raw = read(mobile + platform + "/handwriting/pins.json")
        require(cards["reader-handwriting-mobile"], json.loads(raw)["source_onnx_sha256"])
        platform_pins[platform] = digest(raw)
    mapping = read(mobile + "src/heocr_desktop/models.py")
    require(mapping, "heocr_modern_measured", "heocr_phist_measured", "heocr_pointed", "heocr_literature")
    photo = read(mobile + "src/heocr_mobile/photo_inference.py")
    for name in ("orient-v1", "ppocrv5_mobile_det"):
        raw = read(root + "models_data/NOTICE." + name)
        require(photo, field(raw, r"sha256\s+([0-9a-f]{64})"), name)
        require(raw, "Apache License")
        records[name] = dict(
            sha256=digest(raw),
            licence="Apache-2.0",
            version=field(
                raw, r"orientation (v[0-9]+)" if name == "orient-v1" else r"PP-OCR(v[0-9]+)_mobile"
            ),
        )
        cards[name] = " ".join(raw.split())
    # Dataset sizes are context for a source, never a claim that every row
    # was sampled. Read only the numeric public row fields from each manifest.
    manifests = {}
    dataset = "datasets/HeOCR/hebrew-print-line-pairs/"
    for name, path in (("pairs", "manifest.json"), ("vilna", "v2/p6-vilna-volumes/manifest.json")):
        revisions = re.findall(r"hebrew-print-line-pairs, revision ([a-f0-9]{40})", cards["reader-print"])
        if len(revisions) != 2:
            raise ValueError("Review print source revisions")
        cited = revisions[0 if name == "pairs" else 1]
        # The 12-17 permanent LFS deletion re-hashed the dataset's history, so the cited ids no longer exist. Each is mapped to
        # the commit with the same manifest bytes (data, 12-18); the manifest sha256 below must still match the recorded one.
        revision = REWRITTEN.get(cited, cited)
        raw = read(HF + dataset + "raw/" + revision + "/" + path)
        rows = json.loads(raw)["rows"]
        rows = rows if name == "pairs" else rows["public"]
        if type(rows) is not int or rows <= 0:
            raise ValueError("Missing public release size")
        manifests[name] = dict(revision=revision, sha256=digest(raw), public_rows=rows)
    sources = {}
    for key, (path, marker) in RULES.items():
        code = read(root + path)
        require(code, marker)
        sources[key] = digest(code)
    return {
        "engine": version,
        "registry_sha256": digest(registry),
        "rules": sources,
        "mobile": platform_pins,
        "manifests": manifests,
        "cards": records,
        "training": training(cards),
    }


def training(cards):
    """Project card training manifests onto an explicit vocabulary. Never ingest raw rows."""
    result = {}

    def add(key, sources, train=None, **extra):
        result[key] = dict(sources=sources, train=train or {}, **extra)

    c = cards["reader-print"]
    require(
        c,
        "trained from scratch",
        "Rivok Labs line dataset",
        "Hebrew print line pairs",
        "plenary records",
        "own printed sheets",
        "open fonts",
        "CC BY-SA 4.0",
        "CC0",
    )
    add(
        "reader-print",
        dict(
            rivok={},
            pairs={},
            official={},
            sheets={},
            rendered={},
            vilna={"lines": count(c, r"([\d,]+) lines from the Vilna")},
        ),
        {"samples": count(c, r"trained on (\d+) million samples") * 1_000_000},
    )
    c = cards["reader-modern"]
    require(c, "trained from scratch", "without any of the 1,087 images", "to look like phone photos", "CC BY-SA 4.0")
    documents = {
        "invented": {"lines": count(c, r"\| ([\d,]+) \| Invented documents drawn")},
        "statistics": {"lines": count(c, r"\| ([\d,]+) \| Printed and scanned statistical tables")},
        "pairs": {"lines": count(c, r"\| ([\d,]+) \| HeOCR's Hebrew print line pairs")},
        "official": {"lines": count(c, r"\| ([\d,]+) \| Knesset plenary records")},
        "publicDocs": {
            "lines": count(c, r"\| ([\d,]+) \| \d+ public documents"),
            "documents": count(c, r"\| (\d+) public documents"),
        },
        "sheets": {"lines": count(c, r"\| ([\d,]+) \| HeOCR's own printed sheets")},
        "inventedForms": {"lines": count(c, r"\| ([\d,]+) \| Forms, letters and notices that HeOCR invented")},
        "publicPages": {
            "lines": count(c, r"\| ([\d,]+) \| \d+ printed pages of public"),
            "pages": count(c, r"\| (\d+) printed pages of public"),
        },
    }
    lines = count(c, r"drawn from ([\d,]+) lines")
    if sum(x["lines"] for x in documents.values()) != lines:
        raise ValueError("Modern training totals disagree")
    add(
        "reader-modern",
        documents,
        {"lines": lines, "samples": count(c, r"trained on (\d+) million samples") * 1_000_000},
        breakdown={
            "statistics": {
                "cbs": count(c, r"Central Bureau of Statistics \(([\d,]+)\)"),
                "insurance": count(c, r"National Insurance Institute \(([\d,]+)\)"),
                "bank": count(c, r"Bank of Israel \(([\d,]+)\)"),
            },
            "official": {
                "parliament": count(c, r"plenary records \(([\d,]+)\)"),
                "gazettes": count(c, r"official gazettes \(([\d,]+)\)"),
            },
        },
    )

    c = cards["tess-modern"]
    require(c, "Rivok Full", "CC0", "CC BY-SA")
    phone = count(c, r"([\d,]+) Phone A") + count(c, r"([\d,]+) Phone B")
    replay = count(c, r"([\d,]+) corrected lines from")
    add(
        "tess-modern",
        {
            "phone": {"pages": count(c, r"([\d,]+)-page TRAIN print pack"), "lines": phone},
            "rivok": {"lines": replay},
        },
        {"lines": phone + replay, "pages_min": count(c, r"([\d,]+)-page TRAIN print pack")},
        breakdown={
            "phone": {"phone_a": count(c, r"([\d,]+) Phone A"), "phone_b": count(c, r"([\d,]+) Phone B")}
        },
    )
    c = cards["tess-oldprint"]
    require(c, "Rivok Full", "public-domain books", "Rivok v2 replay", "rendered historical")
    add(
        "tess-oldprint",
        dict(books={}, rivok={}, historical={}),
        steps=count(c, r"checkpoint at ([\d,]+) training steps"),
    )
    c = cards["tess-literature"]
    require(c, "Rivok Full", "public-domain books", "replay and rendered")
    add(
        "tess-literature",
        dict(books={}, replay={}, historical={}),
        {"lines": count(c, r"([\d,]+) training lines")},
        steps=count(c, r"checkpoint at ([\d,]+) training steps"),
    )
    c = cards["tess-pointed"]
    require(c, "public-domain book scans")
    lines = count(c, r"fine-tuned on ([\d,]+) real pointed lines")
    add(
        "tess-pointed",
        {"pointedBooks": {"lines": lines}},
        {"lines": lines, "samples": count(c, r"([\d,]+) samples seen")},
        parent=field(c, r"old-print (v[\d.]+), fine-tuned"),
    )
    c = cards["reader-pointed"]
    require(c, "Private photographs of a printed Hebrew Bible", "are drawn with open fonts", "vowel marks only")

    def row(label, step):
        """One cell of the card's table of sources: | source | step 2 | step 3 |."""
        cells = field(c, r"\| (" + label + r"[^|]*\|[^|]*\|[^|]*)\|").split("|")
        return int(cells[step - 1].replace(",", "").replace("*", ""))

    drawn = {
        "pby": row("Project Ben-Yehuda", 2),
        "parliament": row("Plenary records", 2),
        "laws": row("Laws of the State", 2),
    }
    marks = {
        "pby": row("Project Ben-Yehuda", 3),
        "photos": row("Private photographs", 3),
        "salkinson": row("Salkinson", 3),
        "nachmuli": row("Nachmuli", 3),
        "openScans": row("Internet Archive", 3),
    }
    convention = {
        "drawn": {"lines": sum(drawn.values())},
        "biblical": {"lines": row("Private photographs", 2)},
        "prayer": {"lines": row("Prayer books", 2)},
    }
    lines = row(r"\*\*Total", 2)
    if sum(x["lines"] for x in convention.values()) != lines or lines != count(c, r"convention:\*\* ([\d,]+) lines"):
        raise ValueError("Pointed training totals disagree")
    add(
        "reader-pointed",
        convention,
        {"lines": lines, "steps": count(c, r"convention:\*\* [\d,]+ lines, ([\d,]+) steps")},
        breakdown={"drawn": drawn, "marks": marks},
        parent=field(c, r"heocr-reader-print (v[\d.]+)\]"),
        encoder=count(c, r"([\d,]+) labelled lines in all"),
        marks=count(c, r"vowel marks only:\*\* ([\d,]+) lines"),
    )
    c = cards["reader-handwriting"]
    require(c, "random initialisation", "NorHand", "Belfort", "third-generation generator", "CC BY 4.0")
    require(c, "Three writers were kept out of training")
    source_writers = count(c, r"written 10 times by each of (\d+) writers") - 3
    hw = {
        "norhand": {"pages": count(c, r"([\d,]+) TRAIN pages of")},
        "belfort": {},
        "pinkas": {"lines": count(c, r"([\d,]+) lines of \*\*The Pinkas")},
        "writers": {"lines": count(c, r"([\d,]+) real modern handwritten TRAIN")},
        "fonts": {"lines": count(c, r"([\d,]+) HeOCR open-font Hebrew")},
        "gen1": {"lines": count(c, r"([\d,]+) lines drawn by HeOCR"), "glyph_writers": source_writers},
        "gen3": {
            "lines": count(c, r"updates on ([\d,]+) lines"),
            "styles": count(c, r"([\d,]+) handwriting styles"),
        },
    }
    add(
        "reader-handwriting",
        hw,
        {"lines_min": sum(x.get("lines", 0) for x in hw.values()), "pages_min": hw["norhand"]["pages"]},
        updates=count(c, r"([\d,]+) further updates"),
        breakdown={
            "gen3": {
                "ballpoint": count(c, r"([\d,]+) ballpoint or gel"),
                "fountain": count(c, r"([\d,]+) fountain-pen"),
                "marker": count(c, r"([\d,]+) marker"),
            }
        },
    )
    c = cards["reader-handwriting-mobile"]
    require(c, "distilled", "INT8")
    pages = field(c, r"Pinkas TRAIN lines from (\w+) eligible pages")
    mobile = {
        "pinkas": {
            "lines": count(c, r"([\d,]+) Pinkas TRAIN"),
            "pages": int(pages)
            if pages.isdigit()
            else "zero one two three four five six seven eight nine ten".split().index(pages),
        },
        "writers": {"lines": count(c, r"([\d,]+) real modern TRAIN")},
        "gen3": {"lines": count(c, r"([\d,]+) generated lines")},
    }
    add(
        "reader-handwriting-mobile",
        mobile,
        {
            "lines": sum(x["lines"] for x in mobile.values()),
            "pages_min": mobile["pinkas"]["pages"],
            "calibration": count(c, r"calibration used ([\d,]+) TRAIN crops"),
        },
        parent=field(c, r"handwriting reader (v[\d.]+)"),
    )
    c = cards["reader-handwriting-nc"]
    nc = {
        "gen1": {"lines": count(c, r"([\d,]+) Gen1 lines")},
        "gen3": {"lines": count(c, r"([\d,]+) Gen3 lines")},
        "fonts": {"lines": count(c, r"([\d,]+) open-font lines")},
        "pinkas": {"lines": count(c, r"([\d,]+) Pinkas TRAIN crops")},
        "writers": {"lines": count(c, r"([\d,]+) modern crops")},
        "diffusion": {"lines": count(c, r"([\d,]+) replay lines")},
    }
    add(
        "reader-handwriting-nc",
        nc,
        {"lines": sum(x["lines"] for x in nc.values()), "samples": count(c, r"([\d,]+) draws")},
        updates=count(c, r"used ([\d,]+) updates"),
    )
    require(
        cards["orient-v1"],
        "from scratch",
        "official gazette",
        "Rivok",
        "synthetic phone",
        "open-licence fonts",
    )
    add(
        "orient-v1",
        dict(
            rivok={},
            official={},
            captures={},
            simulated={},
            openFonts={"font_count": count(cards["orient-v1"], r"([\d,]+) open-licence fonts")},
        ),
    )
    require(cards["ppocrv5_mobile_det"], "has not changed it")
    add("ppocrv5_mobile_det", dict(detector={}))
    for rec in result.values():
        for stage, totals in rec.get("breakdown", {}).items():
            parent = rec["marks"] if stage == "marks" else rec["sources"][stage]["lines"]
            if sum(totals.values()) != parent:
                raise ValueError("Training breakdown disagrees with the stage total")
    return result
