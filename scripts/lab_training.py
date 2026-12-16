"""Count only pinned TRAIN line manifests. The site rebuild uses the numeric projection."""

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

SNAPSHOT = Path(__file__).with_name("lab_training.json")
# The modern H4 and historical O1 jobs, respectively. These are digests of
# TRAIN labels.jsonl inputs. A different revision needs a new source mapping.
PINS = {
    "reader-modern": (
        "e325e45b63b8268119c83b20b3cd7dc28b2686c385cb4df6cc6aed781e1922e5",
        "6250104e5ce795b44ccf04b3cd315ffb30faca73ade0f6c0a3e8023644b38d69",
    ),
    "reader-print": (
        "bae449625a31bc4066ec5042e530b880ea2e1607525bcb9c91e3a4d3a69d46b9",
        "875916e8bcb48cf37713bdd9fc0d476e3f4e8271a8bc7e3d809e8af791a401ee",
    ),
}
LANES = {
    "rivok": ("rivok-full-replay",),
    "pairs": ("lit", "pt"),
    "official": ("issuer-723-native", "knesset-v1-native", "knesset-v1-new"),
    "sheets": ("cap-real_scan", "cap-real_phone", "cap-hard-phone", "cap-hard-scan"),
    "rendered": ("sp", "sp2"),
    "vilna": ("rashi", "vil"),
}


def project(path, key):
    """Never serialize text, identifiers, filenames or free-form metadata."""
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != PINS[key][1]:
            raise ValueError("Wrong TRAIN manifest")
        f.seek(0)
        lanes = {lane: source for source, names in LANES.items() for lane in names}
        lines, docs = Counter(), defaultdict(set)
        for raw in f:
            row = json.loads(raw)
            source = lanes[row["lane"]]
            lines[source] += 1
            # In the render packs doc is the page, namespaced by generation
            # batch. Elsewhere it identifies a document, volume or source PDF.
            batch = row["id"].split("_", 1)[0] if source == "rendered" else ""
            docs[source].add((batch, row["doc"]))
    return {
        source: {
            "lines": lines[source],
            ("pages" if source == "rendered" else "documents"): len(docs[source]),
        }
        for source in LANES
        if lines[source]
    }


def apply(lock, snapshot):
    if set(snapshot) != set(PINS):
        raise ValueError("Missing training projection")
    for key, (card, _) in PINS.items():
        if lock["cards"][key]["sha256"] != card:
            raise ValueError("Training card changed, verify the corresponding job and recompute counts")
        sources = snapshot[key]
        rec = lock["training"][key]
        if set(sources) != set(rec["sources"]):
            raise ValueError("Unexpected TRAIN sources")
        for name, totals in sources.items():
            if set(totals) != {"lines", "pages" if name == "rendered" else "documents"} or any(
                type(x) is not int or x <= 0 for x in totals.values()
            ):
                raise ValueError("Invalid TRAIN totals")
            if any(totals[k] != n for k, n in rec["sources"][name].items()):
                raise ValueError("Source counts disagree with the pinned release")
        rec["sources"] = sources
        rec["train"].update(
            lines=sum(v["lines"] for v in sources.values()), pages_min=sources["rendered"]["pages"]
        )
