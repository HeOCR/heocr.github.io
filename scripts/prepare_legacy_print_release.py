"""Stage the admitted legacy refresh and switch the site catalogue after Hub readback."""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory


REPO = "HeOCR/heocr-contribute-kits"
KINDS = {"print": "P", "write": "W"}
CATALOGUE = Path(__file__).resolve().parents[1] / "help" / "packages.json"
PDF_ID = re.compile(r"[PW]-(02|05|10|15|20|30)-(0[1-9]|10)")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(folder, expected):
    path = folder / "refresh-manifest.json"
    if digest(path) != expected:
        raise ValueError("refresh manifest SHA-256 differs from the admission")
    manifest = json.loads(path.read_bytes())
    if (manifest["schema"] != "heocr.legacy_print_refresh.v1" or manifest["source_dataset"] != REPO
            or not re.fullmatch(r"[0-9a-f]{40}", manifest["source_revision"])):
        raise ValueError("unexpected legacy kit manifest or source revision")
    packages = {row["package_id"]: row for row in manifest["packages"]}
    if len(packages) != len(manifest["packages"]) or len(packages) != 120:
        raise ValueError("expected all 120 distinct legacy packages")
    for package, row in packages.items():
        if not PDF_ID.fullmatch(package):
            raise ValueError(f"unexpected legacy package ID: {package}")
        kind = "print" if package.startswith("P-") else "write"
        if row["pdf"] != f"{kind}/{package}.pdf":
            raise ValueError(f"unexpected legacy PDF path: {package}")
    return manifest, packages


def verify_page_credits(before, after, expected_pages, share_alike):
    import pymupdf

    with pymupdf.open(before) as original, pymupdf.open(after) as refresh:
        if len(original) != expected_pages or len(refresh) != expected_pages:
            raise ValueError(f"{before.name}: page count differs from published page codes")
        if share_alike:
            cover = refresh[0].get_text()
            if "Hebrew Wikisource contributors" not in cover or "https://creativecommons.org/licenses/by-sa/4.0/" not in cover:
                raise ValueError(f"{after.name}: cover is missing its CC BY-SA credit or licence notice")
        for index, (old, new) in enumerate(zip(original, refresh, strict=True), 1):
            old_uris = [link.get("uri") for link in old.get_links()]
            new_uris = [link.get("uri") for link in new.get_links()]
            if old.get_text() != new.get_text() or old_uris != new_uris:
                raise ValueError(f"{before.name} page {index}: printed text or credit links changed")


def validate_pdf(path, record):
    if path.stat().st_size != record["bytes"] or digest(path) != record["sha256"]:
        raise ValueError(f"{path.name}: PDF differs from its manifest")


def stage(source, refresh, expected, output):
    manifest, packages = read_manifest(refresh, expected)
    if output.exists():
        raise FileExistsError(output)
    seen = set()
    with TemporaryDirectory(prefix=".legacy-kit-stage-", dir=output.parent) as temp:
        payload = Path(temp) / "payload"
        payload.mkdir()
        for kind, prefix in KINDS.items():
            original_manifest = source / kind / "manifest.json"
            if digest(original_manifest) != manifest["source_manifests_sha256"][kind]:
                raise ValueError(f"{kind}: published source manifest does not match the refresh")
            original = json.loads(original_manifest.read_bytes())
            share_alike = {page for page, row in original.get("pages", {}).items() if row["licence"] == "CC BY-SA 4.0"}
            directory = payload / kind
            directory.mkdir()
            for entry in original["packages"]:
                package = entry["package_id"]
                record = packages[package]
                if (package in seen or not package.startswith(f"{prefix}-") or record["page_ids"] != entry["page_ids"]
                        or entry["pdf"] != f"{package}.pdf" or record["source_pdf_sha256"] != entry["sha256"]):
                    raise ValueError(f"{package}: source page codes or PDF pin changed")
                old_pdf = source / record["pdf"]
                new_pdf = refresh / record["pdf"]
                validate_pdf(old_pdf, entry)
                validate_pdf(new_pdf, record)
                verify_page_credits(old_pdf,new_pdf,len(entry["page_ids"]) + 1,not share_alike.isdisjoint(entry["page_ids"]))
                shutil.copyfile(new_pdf, directory / entry["pdf"])
                entry.update(sha256=record["sha256"], bytes=record["bytes"])
                seen.add(package)
            (directory / "manifest.json").write_text(json.dumps(original, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if seen != packages.keys():
            raise ValueError("the published source manifests and the refresh list different packages")
        shutil.copyfile(refresh / "refresh-manifest.json", payload / "refresh-manifest.json")
        payload.rename(output)
    pages = sum(len(record["page_ids"]) + 1 for record in packages.values())
    print(f"{len(seen)} PDFs and {pages} pages staged with identical printed text and credit links")


def update_catalogue(published, prepared, expected, revision, path):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("expected the published Hugging Face commit SHA")
    manifest, packages = read_manifest(published, expected)
    for record in packages.values():
        validate_pdf(published / record["pdf"], record)
    for kind in KINDS:
        manifest_path = Path(kind) / "manifest.json"
        if (published / manifest_path).read_bytes() != (prepared / manifest_path).read_bytes():
            raise ValueError(f"{kind}: published manifest differs from the prepared credits and PDF pins")

    data = json.loads(path.read_bytes())
    seen = set()
    for entry in data["packages"]:
        if entry["verb"] not in KINDS:
            continue
        package = entry["id"]
        record = packages[package]
        if package in seen or entry["code"] != package or record["pdf"].split("/")[0] != entry["verb"]:
            raise ValueError(f"{package}: catalogue identity or kind differs from the refresh")
        root = f"https://huggingface.co/datasets/{REPO}/resolve"
        new_url = f"{root}/{revision}/{record['pdf']}"
        if entry["url"] not in (f"{root}/{manifest['source_revision']}/{record['pdf']}", new_url):
            raise ValueError(f"{package}: unexpected current catalogue URL")
        entry.update(url=new_url, bytes=record["bytes"])
        seen.add(package)
    if seen != {key for key in packages if key.startswith("P-")}:
        raise ValueError("only the complete print subset may appear on the site")
    with TemporaryDirectory(prefix=".legacy-catalogue-", dir=path.parent) as temp:
        updated = Path(temp) / path.name
        updated.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        updated.replace(path)
    print(f"{len(seen)} legacy links pinned to {revision}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("stage", help="verify the original PDFs and prepare a Hub upload folder")
    prepare.add_argument("source", type=Path)
    prepare.add_argument("refresh", type=Path)
    prepare.add_argument("admission_sha256")
    prepare.add_argument("output", type=Path)
    links = commands.add_parser("update-catalogue", help="verify published readback bytes and replace the site links")
    links.add_argument("published", type=Path)
    links.add_argument("prepared", type=Path)
    links.add_argument("admission_sha256")
    links.add_argument("revision")
    links.add_argument("--catalogue", type=Path, default=CATALOGUE)
    args = parser.parse_args()
    if args.command == "stage":
        stage(args.source, args.refresh, args.admission_sha256, args.output)
    else:
        update_catalogue(args.published, args.prepared, args.admission_sha256, args.revision, args.catalogue)


if __name__ == "__main__":
    main()
