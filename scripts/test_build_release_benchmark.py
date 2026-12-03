"""Exercise the release renderer without using evaluation results."""

import copy
import hashlib
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

import benchmark_release_data as release
import build_release_benchmark as builder
import reader_access

UNKNOWN = '<span class="reader-access" data-access="unknown"></span>'


def example():
    names = [{"id": f"example-{index}", "label": f"Example Reader {index}"} for index in range(1, 11)]
    # The modern table requires its registered HeOCR candidate.
    names.append({"id": builder.HEOCR_ROLE["p-mod-open"], "label": "Fixture registered model"})
    rows = [
        {"reader": name["id"], "cer": 0, "chars": 100, "edits": 0, "wer": 0, "words": 50,
         "word_edits": 0, "missed_numbers": 0, "ref_numbers": 2}
        for name in names
    ]
    carrier_counts = dict(zip(release.CARRIER_IDS, (22, 1, 5, 2, 0, 8, 6)))
    groups = {
        carrier: {"carriers": count, "readers": copy.deepcopy(rows) if count else []}
        for carrier, count in carrier_counts.items()
    }
    return {
        "schema": release.SCHEMA,
        "readers": names,
        "modern_print": {
            "aggregate_sha256": "0" * 64, "carriers": 22, "category_order": 1, "dataset": "Fixture",
            "issue_clusters": 3, "line_cer": None, "metric": "page_cer", "pages": 17, "score_scope": "Fixture",
            "view_labels": {"all": "Fixture all", "filtered": "Fixture subset"},
            "views": {"all": groups, "filtered": copy.deepcopy(groups)},
        },
        "welfare_reports": {
            "benchmark": "Fixture closed aggregate", "field_value_occurrences": 10, "metric": "field_recall_pct",
            "paddle_status": "Fixture", "page_cer": None, "pages": 2, "reports": 1, "score_scope": "Fixture",
            "readers": [{"reader": "example-1", "hits": 9, "field_recall_pct": 90, "ci95": [70, 100]}],
        },
    }


def table_block(output, table_id):
    """One table with the notes that travel with it."""
    rest = output.split(f'id="{table_id}"', 1)[1]
    table, after = rest.split("</table></div>", 1)
    claim = re.match(r'(?:<p class="benchmark-claim">.*?</p>)?', after).group(0)
    after = after[len(claim):]
    notes = after.split("</details></div>", 1)[0] if after.startswith('<details class="benchmark-notes ') else ""
    return table + claim + notes


class PageText(HTMLParser):
    """The text a reader sees before opening anything, and every id and note link."""

    VOID = {"br", "img", "input", "meta", "link", "hr", "source"}

    def __init__(self, markup):
        super().__init__()
        self.stack, self.visible, self.ids, self.marks, self.open_notes = [], [], [], [], []
        # Text outside every notes box and explainer (it may still sit in a history block the reader opens).
        self.unboxed = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        classes = attrs.get("class", "").split()
        if tag == "a" and self.stack and "benchmark-note-mark" in self.stack[-1][1]:
            self.marks.append(attrs)
        if tag == "details" and {"benchmark-notes", "benchmark-info"} & set(classes) and "open" in attrs:
            self.open_notes.append(attrs)
        if tag not in self.VOID:
            self.stack.append((tag, classes))

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop()[0] != tag:
            pass

    def handle_data(self, data):
        tags = [tag for tag, _ in self.stack]
        hidden = "details" in tags and "summary" not in tags[tags.index("details"):]
        if not hidden and not {"script", "style", "head"} & set(tags):
            self.visible.append(data)
        if not any({"benchmark-notes", "benchmark-info"} & set(classes) for _, classes in self.stack):
            self.unboxed.append(data)


def published_page(lang):
    """The page as the site publishes it."""
    import build_benchmarks as site
    data = release.load(site.PUBLISHED_V0, site.PUBLISHED_V0_SHA256)
    data["open"].update(reference_lines=site.MODERN_REFERENCE_LINES, matched_pages=site.MODERN_MATCHED_PAGES)
    return builder.page(
        lang, data, 31, historical=json.loads(site.HISTORICAL_V01.read_bytes()),
        api_rows=tuple(r for r in json.loads(site.LEADERBOARD.read_bytes())["rows"] if "diagnostic" in r),
        pbyh=release.load_pbyh_v1(site.PBYH_V1, site.PBYH_V1_SHA256),
        pbyh_v0=release.load_pbyh(site.PBYH_V0, site.PBYH_V0_SHA256),
        pointed=release.load_pbyh_pointed(site.PBYH_POINTED, site.PBYH_POINTED_SHA256),
        unified=release.load_unified(site.UNIFIED, site.UNIFIED_SHA256), row_notes=site_row_notes())


def site_row_notes():
    import build_benchmarks as site
    return release.load_row_notes(site.ROW_NOTES, site.ROW_NOTES_SHA256, site.PUBLISHED_V0_SHA256)


class ReleaseBuilderTest(unittest.TestCase):
    def test_layout_and_accessible_tables(self):
        data = release.validate(example())
        for lang, t in builder.T.items():
            output = builder.page(lang, data, public_pages=16)
            opened, closed = output.split('id="closed"', 1)
            self.assertEqual(opened.count("Example Reader 10"), 10)
            self.assertEqual(opened.count("<caption"), 10)
            self.assertIn('data-score-view value="filtered" checked', opened)
            self.assertIn('data-score-view value="all"', opened)
            self.assertIn('data-score-capture value="pooled" checked', opened)
            self.assertIn(t["all_images"].format(count=22), opened)
            self.assertNotIn('value="issuer-scan"', opened)
            self.assertNotIn('id="p-mod-open-all-issuer-scan"', opened)
            self.assertIn('<details class="method benchmark-details" id="p-mod-open-alternatives">', opened)
            self.assertIn(t["capture_notes"]["phone"], opened)
            self.assertIn(f'{t["carriers"]["phone"]} (13)', opened)
            self.assertNotIn('data-score-capture value="phone-a"', opened)
            self.assertNotIn('data-score-capture value="phone-b"', opened)
            self.assertIn(t["metric_help"]["cer"], opened)
            self.assertNotIn(t["in_progress"][0], opened)
            self.assertIn(t["in_progress"][0], closed)
            self.assertIn(t["more_sets"], closed)
            prefix = "" if lang == "he" else "../"
            self.assertIn(f'<script src="{prefix}benchmark-controls.js" defer>', output)
            self.assertNotIn("Example Reader ", closed)
            self.assertNotIn("90.00%", output)
            self.assertIn(t["closed_missing"], closed)
            self.assertIn(t["published"].format(public=16, registered=17), opened)
            self.assertNotIn("launch conditions", output.lower())
            self.assertIn(builder.DATASET, opened)

    def test_the_registered_model_is_shown_even_when_another_heocr_row_scores_lower(self):
        raw = example()
        names = raw["readers"]
        for index, (key, label) in enumerate((
            ("heocr-lower", "Example lower-error model"),
            ("heocr-stock", "Example stock pipeline"),
        )):
            old_id = names[index]["id"]
            names[index].update(id=key, label=label)
            for view, groups in raw["modern_print"]["views"].items():
                for carrier, group in groups.items():
                    for row in group["readers"]:
                        if row["reader"] == old_id:
                            row.update(reader=key, edits=0, cer=release.Decimal(0))
                        if row["reader"] == builder.HEOCR_ROLE["p-mod-open"]:
                            row.update(edits=40, cer=release.Decimal("0.4"))
        raw["welfare_reports"]["readers"][0]["reader"] = names[0]["id"]
        for lang in builder.T:
            output = builder.page(lang, release.validate(raw))
            self.assertEqual(output.count('<tr class="ours">'), 10)
            self.assertEqual(output.count("<bdi>HeOCR modern MEASURED v1.0</bdi>"), 10)
            self.assertNotIn("Example lower-error model", output)
            self.assertNotIn("Example stock pipeline", output)
        missing = example()
        missing["readers"][-1]["id"] = "heocr-other"
        for groups in missing["modern_print"]["views"].values():
            for group in groups.values():
                for row in group["readers"]:
                    if row["reader"] == builder.HEOCR_ROLE["p-mod-open"]:
                        row["reader"] = "heocr-other"
        with self.assertRaisesRegex(ValueError, "registered HeOCR row"):
            builder.page("en", release.validate(missing))

    def test_c1_table_takes_hosted_rows_with_their_notes_and_never_highlights_the_flagged_one(self):
        import build_benchmarks as site
        import html as htmllib
        data = release.load(site.PUBLISHED_V0, site.PUBLISHED_V0_SHA256)
        notes = site_row_notes()
        with self.assertRaisesRegex(ValueError, "No required row note"):
            builder.page("en", data)
        with self.assertRaisesRegex(ValueError, "another scores file"):
            release.load_row_notes(site.ROW_NOTES, site.ROW_NOTES_SHA256, "0" * 64)
        api_rows = tuple(r for r in json.loads(site.LEADERBOARD.read_bytes())["rows"] if "diagnostic" in r)
        for lang, t in builder.T.items():
            output = builder.page(lang, data, api_rows=api_rows, row_notes=notes)
            main = output.split('id="p-mod-open"', 1)[1].split("</article>", 1)[0]
            table = table_block(main, "p-mod-open-filtered-pooled")
            for name in ("Claude Haiku 5.5", "Gemini 3.8 Flash (Vertex), flagged diagnostic", "Google Cloud Vision",
                         "Google Document AI OCR"):
                self.assertIn(f"<bdi>{name}", table)
            self.assertEqual(len(re.findall(r"<bdi>HeOCR [^<]*</bdi>", table.split("</tbody>")[0])), 1)
            rows = re.findall(r'<tr(?: class="ours")?><th scope="row">.*?</tr>', table)
            gemini = next(row for row in rows if "flagged diagnostic" in row)
            self.assertNotIn("benchmark-best", gemini)
            # A column mark sits on the lowest non-flagged figure; the flagged row neither takes nor withholds it.
            values = [[float(v) for v in re.findall(r'<strong class="benchmark-score">(?:<span[^>]*>)?<bdi dir="ltr">([\d.]+)%', row)]
                      for row in rows]
            for column in range(3):
                lowest = min(v[column] for v, row in zip(values, rows) if "flagged diagnostic" not in row)
                marked = [v[column] for v, row in zip(values, rows)
                          if 'class="benchmark-best"' in re.findall(r'<td class="num">.*?</td>', row)[column]]
                self.assertEqual(marked, [lowest] * len(marked), column)
                self.assertTrue(marked, column)
            # One name for Gemini across the page.
            self.assertEqual(set(re.findall(r"<bdi>(Gemini[^<]*)</bdi>", output)), {builder.GEMINI_NAME})
            # Every table, in every view and capture, carries the notes of its own rows and the table-wide notes.
            table_ids = re.findall(r'<div id="(p-mod-open-(?:all|filtered)-[a-z-]+?)" class="benchmark-table', main)
            self.assertGreater(len(table_ids), 5)
            for table_id in table_ids:
                block = table_block(main, table_id)
                shown, noted = block.split("</thead>", 1)[1].split("</tbody>", 1)
                for key, row_note in notes["rows"].items():
                    name = builder.CANON.get(key, "Rivok PaddleOCR" if key == "paddle" else key)
                    if f"<bdi>{builder.e(name)}</bdi>" in shown:
                        self.assertIn(builder.e(builder.page_text(lang, row_note["note"], builder.C1_HE)), noted,
                                      (table_id, key))
                for note in notes["table"]:
                    shown_note = builder.e(builder.page_text(lang, note, builder.C1_HE))
                    if note.startswith(builder.VERDICT_START) and not builder.T[lang]["show_verdict"]:
                        self.assertNotIn(shown_note, noted, table_id)  # the Hebrew page drops it (owner review)
                        continue
                    self.assertIn(shown_note, noted, table_id)
            for key in ("claude-haiku-5-5", "gemini-3-8-flash", "google-vision", "google-docai", "paddle"):
                self.assertIn(builder.e(builder.page_text(lang, notes["rows"][key]["note"], builder.C1_HE)), table)

    def test_primary_order_and_independent_minima(self):
        rows = [
            {"name": "Slower", "cells": [builder.error_rate(4, 100), builder.error_rate(1, 10)]},
            {"name": "Faster", "ours": True, "model_url": "download.html",
             "cells": [builder.error_rate(3, 100), builder.error_rate(2, 10)]},
            {"name": "Tied", "cells": [builder.error_rate(3, 100), builder.error_rate(0, 0)]},
        ]
        t = builder.T["en"]
        table = builder.result_table(t, "fixture", "Fixture", ("cer", "wer"), rows)
        body = re.findall(r'<tr(?: class="ours")?><th scope="row">.*?</tr>', table)
        self.assertEqual([row.partition("<bdi>")[2].partition("</bdi>")[0] for row in body],
                         ["Faster", "Tied", "Slower"])
        self.assertRegex(body[0], 'class="benchmark-best"><bdi dir="ltr">3.00%')
        self.assertRegex(body[1], 'class="benchmark-best"><bdi dir="ltr">3.00%')
        self.assertRegex(body[2], 'class="benchmark-best"><bdi dir="ltr">10.00%')
        self.assertEqual(table.count('class="benchmark-best"'), 3)
        self.assertIn('<small class="benchmark-fraction"><bdi dir="ltr">3 / 100</bdi></small>', body[0])
        self.assertIn('<td class="num">—</td>', body[1])

    def test_access_badges_and_lowest_open_highlight(self):
        rows = [
            {"name": "Google Cloud Vision", "cells": [builder.error_rate(1, 100), builder.error_rate(1, 10)]},
            {"name": "HeOCR modern MEASURED v1.0", "ours": True,
             "cells": [builder.error_rate(2, 100), builder.error_rate(1, 10)]},
            {"name": "Rivok Full", "cells": [builder.error_rate(3, 100), builder.error_rate(2, 10)]},
            {"name": "Google Drive built-in OCR", "cells": [(None, ""), (None, "")]},
        ]
        for lang in builder.T:
            table = builder.result_table(builder.T[lang], "fixture", "Fixture", ("cer", "wer"), rows)
            body = re.findall(r'<tr(?: class="ours")?><th scope="row">.*?</tr>', table)
            self.assertIn('data-access="paid"', body[0])
            self.assertIn('data-access="open"', body[1])
            self.assertIn('data-access="free_closed"', body[3])
            self.assertIn(reader_access.LABEL[lang]["open"], body[1])
            # CER: the paid reader is lowest overall; HeOCR is lowest among open readers.
            self.assertRegex(body[0], 'class="benchmark-best"><bdi dir="ltr">1.00%')
            self.assertRegex(body[1], 'class="benchmark-best-open"><bdi dir="ltr">2.00%')
            self.assertIn(reader_access.BEST_OPEN[lang], body[1])
            # WER: an open reader tied for lowest overall gets the overall highlight only.
            self.assertRegex(body[1], 'class="benchmark-best"><bdi dir="ltr">10.00%')
            self.assertEqual(table.count('class="benchmark-best-open"'), 1)
            self.assertNotIn("benchmark-best-open", body[2])

    def test_published_pbyh_rows_name_the_candidate_and_rank_mark_recall_upward(self):
        import build_benchmarks as site
        pbyh = release.load_pbyh_v1(site.PBYH_V1, site.PBYH_V1_SHA256)
        pbyh_v0 = release.load_pbyh(site.PBYH_V0, site.PBYH_V0_SHA256)
        pointed = release.load_pbyh_pointed(site.PBYH_POINTED, site.PBYH_POINTED_SHA256)
        for lang, t in builder.T.items():
            output = builder.page(lang, release.validate(example()), pbyh=pbyh, pointed=pointed, pbyh_v0=pbyh_v0)
            unpointed = output.split('id="pby-h-open"', 1)[1].split("</article>", 1)[0]
            self.assertIn(f'<a href="{builder.LITERATURE_MODEL}"><bdi>HeOCR literature MEASURED v1.0</bdi></a>', unpointed)
            self.assertNotIn("A-full 35k", output)
            self.assertEqual(unpointed.count('<tr class="ours">'), 1)
            self.assertEqual(output.count('id="pby-h-open"'), 1)
            self.assertIn('id="pby-h-v0"', output)
            panel = output.split('id="pby-h-pointed"', 1)[1].split("</article>", 1)[0]
            self.assertIn(f'<a href="#pby-h-pointed">{t["pointed"]}</a>', output)
            self.assertIn(t["pointed_editions"], panel)
            rows = re.findall(r'<tr(?: class="ours")?><th scope="row">.*?</tr>', panel)
            self.assertIn("Google Document AI OCR", rows[0])
            # Mark recall: highest wins overall (Document AI), and the open highlight goes to HeOCR pointed.
            self.assertIn(f'91.46%</bdi><span class="benchmark-sr-only"> ({t["best_high"]})', rows[0])
            ours = next(row for row in rows if "HeOCR pointed MEASURED v1.0" in row)
            self.assertIn(f'80.09%</bdi><span class="benchmark-sr-only"> ({reader_access.BEST_OPEN_HIGH[lang]})', ours)
            self.assertIn(f'href="{builder.POINTED_MODEL}"', ours)
            self.assertNotIn("benchmark-fraction", panel)

    def test_pbyh_v1_numbers_equal_the_approved_draft(self):
        """Figures from PUBLIC_ROW_PBYH_V1_U.md (restricted-eval PR 2046, draft 6b390c31): CER B, CER A, intervals."""
        import build_benchmarks as site
        draft = {
            "HeOCR literature MEASURED v1.0": ("3.85", "5.26", "2.82–5.23", "2.39–5.85"),
            "HeOCR pointed MEASURED v1.0": ("3.88", "5.29", "2.84–5.32", "2.36–5.43"),
            "HeOCR P-hist MEASURED v1.1": ("4.07", "5.47", "3.02–5.42", "2.54–6.05"),
            "Rivok Tesseract Lite": ("4.15", "4.15", "3.15–5.59", "2.79–6.24"),
            "HeOCR P-hist MEASURED v1.0": ("4.39", "5.79", "3.20–5.93", "2.67–6.63"),
            "Rivok Tesseract Full": ("4.57", "4.57", "3.49–6.10", "3.07–6.50"),
            "Tesseract heb best": ("7.18", "7.18", "5.85–9.06", "5.49–10.19"),
            "Tesseract heb fast": ("7.45", "7.45", "6.17–9.19", "5.91–10.50"),
            "Google Cloud Vision": ("12.68", "12.68", "4.00–25.17", "3.85–30.29"),
            "Google Document AI OCR": ("13.30", "9.19", "4.67–25.82", "4.46–30.66"),
            "Rivok PaddleOCR": ("16.91", "16.91", "8.22–29.06", "7.91–33.78"),
        }
        data = release.load_pbyh_v1(site.PBYH_V1, site.PBYH_V1_SHA256)
        self.assertEqual((data["pages"], data["works"], data["books"], data["lines"], data["masked_lines"]),
                         (96, 28, 12, 3537, 465))
        loaded = {builder.PBYH_V1_NAMES.get(r["id"], (r["label"],))[0]: r for r in data["readers"]
                  if r["status"] == "scored"}
        self.assertEqual(set(loaded), set(draft))
        for name, (b, a, work, book) in draft.items():
            row = loaded[name]
            self.assertEqual((str(row["cer_b"]), str(row["cer_a"])), (b, a), name)
            self.assertEqual(("–".join(row["ci_work"]), "–".join(row["ci_book"])), (work, book), name)
        self.assertEqual(loaded["Google Document AI OCR"]["a_pages"], 94)
        self.assertEqual([r["id"] for r in data["readers"] if r["status"] == "not_run"], ["google-drive"])
        for lang, t in builder.T.items():
            output = builder.page(lang, release.validate(example()), pbyh=data)
            article = output.split('id="pby-h-open"', 1)[1].split("</article>", 1)[0]
            self.assertEqual(len(t["pbyh_v1_notes"]), 5)
            for note in t["pbyh_v1_notes"]:
                self.assertIn(builder.e(note), article)
            for value in ("3.85%", "5.26%", "4.15%", "4.57%", "7.18%", "12.68%", "13.30%"):
                self.assertIn(f'<bdi dir="ltr">{value}</bdi>', article)
            # The held pointed stratum has no figure here, and no verdict box.
            self.assertNotIn("benchmark-verdict", article)
            self.assertNotIn("pointed results", article)

    def test_combined_table_pbyh_column_is_v1_version_b(self):
        import build_benchmarks as site
        pbyh = release.load_pbyh_v1(site.PBYH_V1, site.PBYH_V1_SHA256)
        data = release.load(site.PUBLISHED_V0, site.PUBLISHED_V0_SHA256)
        historical = json.loads(site.HISTORICAL_V01.read_bytes())
        for lang in builder.T:
            output = builder.page(lang, data, historical=historical, pbyh=pbyh, row_notes=site_row_notes())
            summary = output.split('id="summary"', 1)[1].split("</section>", 1)[0]
            rows = re.findall(r"<tr[^>]*><th scope=\"row\">.*?</tr>", summary)
            self.assertIn("PBY-H v1 (B)", summary)
            self.assertIn("3.85%", rows[0])
            self.assertIn("HeOCR literature MEASURED v1.0", rows[0])
            for name, value in (("Rivok Lite", "4.15%"), ("Rivok Full", "4.57%"), ("Tessdata Best Hebrew", "7.18%"),
                                ("Google Cloud Vision", "12.68%"), ("Google Document AI OCR", "13.30%")):
                self.assertIn(value, next(row for row in rows if name in row))

    def test_combined_table_comes_first_and_lists_only_readers_in_two_sets(self):
        import build_benchmarks as site
        from fractions import Fraction
        historical = json.loads(site.HISTORICAL_V01.read_bytes())
        pbyh = release.load_pbyh_v1(site.PBYH_V1, site.PBYH_V1_SHA256)
        pbyh_v0 = release.load_pbyh(site.PBYH_V0, site.PBYH_V0_SHA256)
        pointed = release.load_pbyh_pointed(site.PBYH_POINTED, site.PBYH_POINTED_SHA256)
        data = release.load(site.PUBLISHED_V0, site.PUBLISHED_V0_SHA256)
        for lang, t in builder.T.items():
            output = builder.page(lang, data, historical=historical, pbyh=pbyh, pointed=pointed, pbyh_v0=pbyh_v0,
                                  row_notes=site_row_notes())
            self.assertLess(output.index('id="summary"'), output.index('id="open"'))
            summary = output.split('id="summary"', 1)[1].split("</section>", 1)[0]
            self.assertIn(t["summary_line"], summary)
            for anchor in ("p-mod-open", "p-hist-open", "pby-h-open", "pby-h-pointed"):
                self.assertIn(f'<a href="#{anchor}">', summary)
            for absent in ("Kraken", "Qwen", "Google Drive", "PaddleOCR (CUDA)"):
                self.assertNotIn(absent, summary)
            rows = re.findall(r"<tr[^>]*><th scope=\"row\">.*?</tr>", summary)
            self.assertIn("HeOCR", rows[0])
            self.assertIn(t["summary_heocr"].replace("'", "&#x27;"), rows[0])
            # A hosted reader the table doesn't list has the lowest modern figure, so HeOCR's isn't marked lowest.
            self.assertIn('class="benchmark-best-open"', rows[0].split("</td>")[0])
            # The modern set's Paddle lane is the same CPU reader as the other sets' Rivok PaddleOCR: one row.
            paddle = [row for row in rows if "PaddleOCR" in row]
            self.assertEqual(len(paddle), 1)
            self.assertIn("Rivok PaddleOCR", paddle[0])
            modern = next(r for r in data["open"]["views"]["filtered"]["pooled"]["readers"] if r["reader_id"] == "paddle")
            self.assertIn(f'<bdi dir="ltr">{float(Fraction(modern["edits"], modern["chars"])) * 100:.2f}%</bdi>', paddle[0])
            google = next(row for row in rows if "Google Cloud Vision" in row)
            # Google's modern cell is filled, with its C1 row note as a numbered footnote.
            self.assertRegex(google.split("</td>")[0], r'<sup class="benchmark-note-mark"><a href="#summary-note-\d"')
            self.assertNotIn("<sup>*</sup>", summary)
            notes = site_row_notes()["rows"]
            for key in ("google-vision", "google-docai", "paddle"):
                self.assertIn(builder.e(builder.page_text(lang, notes[key]["note"], builder.C1_HE)), summary)
            self.assertNotIn("flagged diagnostic", summary)
            # Every number is one the per-set tables show.
            tables = output.split('</section>', 1)[1]
            for value in re.findall(r"<bdi dir=\"ltr\">([\d.]+%)</bdi>", summary):
                self.assertIn(f'<bdi dir="ltr">{value}</bdi>', tables)

    def test_unified_table_shows_the_file_as_it_is_with_no_highlight_or_winner_wording(self):
        import build_benchmarks as site
        unified = release.load_unified(site.UNIFIED, site.UNIFIED_SHA256)
        data = release.load(site.PUBLISHED_V0, site.PUBLISHED_V0_SHA256)
        historical = json.loads(site.HISTORICAL_V01.read_bytes())
        for lang in builder.T:
            output = builder.page(lang, data, historical=historical, unified=unified, row_notes=site_row_notes())
            self.assertLess(output.index('id="summary"'), output.index('id="unified"'))  # owner 2026-11-29: combined table first
            table = output.split('id="unified"', 1)[1].split("</section>", 1)[0]
            self.assertIn(builder.e(builder.UNIFIED_COPY[lang]["line"]), table)
            for text in [unified["note"], unified["settings_note"], unified["interval"],
                         *(row["note"] for row in unified["readers"] if "note" in row)]:
                self.assertIn(builder.e(builder.page_text(lang, text, builder.UNIFIED_HE)), table)
            for absent in ("benchmark-best", 'class="ours"', "Lowest", "winner", "significan"):
                self.assertNotIn(absent, table)
            rows = re.findall(r'<tr><th scope="row">.*?</tr>', table)
            self.assertEqual(len(rows), len(unified["readers"]))
            self.assertNotIn("old-print MEASURED", output)
            heocr = [row for row in rows if "<bdi>HeOCR " in row]
            self.assertEqual(len(heocr), 5)
            self.assertEqual([row for row in heocr if '<td class="num">—</td>' not in row], [rows[0]])
            self.assertIn("HeOCR P-hist MEASURED v1.1", rows[0])
            reasons = {row["reason"] for row in unified["readers"] if row["unified_cer"] is None}
            site_wording = table
            for reason in sorted(reasons, key=len, reverse=True):
                site_wording = site_wording.replace(builder.e(builder.page_text(lang, reason, builder.UNIFIED_HE)), "")
            self.assertNotIn("not run", site_wording)
            for row, html_row in zip(unified["readers"], rows):
                self.assertIn(builder.e(builder.unified_name(row)), html_row)
                text = row["reason"] if row["unified_cer"] is None else row.get("note")
                if text is not None:
                    # The row's number leads to its own note.
                    mark = re.search(r'href="#(unified-note-\d+)"', html_row).group(1)
                    note = table.split(f'<li id="{mark}" class="note">', 1)[1].split("</li>", 1)[0]
                    self.assertIn(builder.e(builder.page_text(lang, text, builder.UNIFIED_HE)), note)
                    self.assertIn(builder.e(builder.unified_name(row)), note)
                if row["unified_cer"] is None:
                    self.assertEqual(html_row.count('<td class="num">—</td>'), 2)
                else:
                    self.assertIn(f'<bdi dir="ltr">{row["unified_cer"] * 100:.2f}%</bdi>', html_row)

    def test_each_page_uses_one_language_and_keeps_notes_collapsed(self):
        notes = site_row_notes()
        import build_benchmarks as site
        unified = release.load_unified(site.UNIFIED, site.UNIFIED_SHA256)
        pinned = {*builder.C1_HE, *builder.UNIFIED_HE}
        for lang, other in (("he", "en"), ("en", "he")):
            output = published_page(lang)
            # No note of the other language, anywhere on the page.
            for key, text in builder.T[other].items():
                if key.endswith(("_note", "_notes", "_caveat", "_intro", "_explain")):
                    lines = text.values() if isinstance(text, dict) else text if isinstance(text, tuple) else (text,)
                    for line in lines:
                        if line is None:  # a note the other language's page drops
                            continue
                        if line not in str(builder.T[lang].get(key)):
                            self.assertNotIn(builder.e(line), output, (lang, key))
            for english in pinned:
                shown, hidden = ((builder.C1_HE | builder.UNIFIED_HE)[english], english)
                if lang == "en":
                    shown, hidden = hidden, shown
                self.assertNotIn(builder.e(hidden), output, (lang, english))
            # The notes of the rows the page shows (the other HeOCR rows, and their notes, are not on it).
            for text in [*(notes["rows"][key]["note"] for key in (*builder.C1_HOSTED, "paddle")), *notes["table"]]:
                if text.startswith(builder.VERDICT_START) and not builder.T[lang]["show_verdict"]:
                    self.assertNotIn(builder.e(builder.page_text(lang, text, builder.C1_HE)), output)  # dropped (owner review)
                    continue
                self.assertIn(builder.e(builder.page_text(lang, text, builder.C1_HE)), output)
            for text in (unified["note"], unified["settings_note"]):
                self.assertIn(builder.e(builder.page_text(lang, text, builder.UNIFIED_HE)), output)
            parsed = PageText(output)
            self.assertEqual(parsed.open_notes, [])
            self.assertEqual(len(parsed.ids), len(set(parsed.ids)), "duplicate ids")
            self.assertGreater(len(parsed.marks), 20)
            for mark in parsed.marks:
                self.assertIn(mark["href"][1:], parsed.ids)
                self.assertEqual(mark["aria-describedby"], mark["href"][1:])
                self.assertTrue(mark["title"])
            # Before anything is opened: no caveat, explainer or set introduction.
            visible = " ".join(parsed.visible)
            for key in ("c1_reference_note", "modern_notes", "view_explain", "modern_intro",
                        "historical_intro", "historical_caveat", "cloud_note", "pbyh_v1_intro", "pbyh_v1_runs",
                        "pointed_intro", "pointed_caveat"):
                if builder.T[lang][key] is not None:  # a note the Hebrew page drops (owner review)
                    self.assertNotIn(builder.T[lang][key], visible, (lang, key))
            for key in ("open_result", "pbyh_v1_title", "pointed_title"):
                self.assertIn(builder.T[lang][key], visible)

    def test_what_eval_requires_stays_visible(self):
        """Eval's binding constraints on the collapsed page (relayed by lead, 2026-11-29)."""
        notes = site_row_notes()
        import build_benchmarks as site
        unified = release.load_unified(site.UNIFIED, site.UNIFIED_SHA256)
        verdict, kept = builder.split_table_notes(notes)
        with self.assertRaisesRegex(ValueError, "ranking sentence"):
            builder.split_table_notes({"table": [verdict, *kept]})
        for lang, t in builder.T.items():
            output = published_page(lang)
            full = builder.e(builder.page_text(lang, builder.RANKING_NOTE, builder.C1_HE))
            first = full.split(". ", 1)[0] + "."
            self.assertNotEqual(first, full)
            # 1. The flagged reader: its name, a tag in every figure cell, and never a mark.
            gemini = [row for row in re.findall(r'<tr(?: class="ours")?><th scope="row">.*?</tr>', output)
                      if "flagged diagnostic</bdi>" in row.split("</th>")[0]]
            self.assertGreater(len(gemini), 5)
            for row in gemini:
                self.assertNotIn("benchmark-best", row)
                figures = [cell for cell in re.findall(r'<td class="num">.*?</td>', row) if "benchmark-score" in cell]
                for cell in figures:
                    self.assertIn(f'<small class="benchmark-flag-tag">{builder.e(t["flag_tag"])}</small>', cell)
            # 2. What a number is: primary metric, view, kept vowel points, PBY-H v0's not-comparable sentence.
            unboxed = " ".join(PageText(output).unboxed)
            for key in ("primary_cer", "pointed_primary", "pbyh_v0_note"):
                self.assertIn(t[key], unboxed, (lang, key))
            self.assertEqual(unboxed.count(t["primary_cer"]), 4)
            summary = output.split('id="summary"', 1)[1].split("</section>", 1)[0]
            heads = summary.split("<thead>", 1)[1].split("</thead>", 1)[0]
            self.assertEqual(heads.count(builder.e(t["modern_views"][0][1])), 2)
            self.assertIn(t["kept_vowels"], heads)
            for panel_id, views in (("p-mod-open", t["modern_views"]), ("p-hist-open-scores", t["historical_views"])):
                for view, label, _ in views:
                    block = table_block(output, f"{panel_id}-{view}-pooled")
                    self.assertIn(f'benchmark-view-caption">{builder.e(label)}</p>',
                                  output.split(f'id="{panel_id}-{view}-pooled"', 1)[1].split("<table>", 1)[0])
            # 3. The unified table's two sentences.
            block = output.split('id="unified"', 1)[1].split("</section>", 1)[0]
            self.assertIn(builder.e(builder.page_text(lang, unified["note"], builder.UNIFIED_HE)),
                          block.split("<table>", 1)[0])
            # 4. Every ordered table carries the ranking sentence; with per-reader intervals, its first sentence.
            tables = re.findall(r'<div id="([^"]+)" class="benchmark-table(?: [^"]*)?">', output)
            self.assertGreaterEqual(len(tables), 18)
            for table_id in tables:
                claim = re.search(r'<p class="benchmark-claim">(.*?)</p>', table_block(output, table_id)).group(1)
                self.assertEqual(claim, first if table_id.startswith("pby-h-open-scores") else full, table_id)
            self.assertIn(f'<p class="benchmark-claim">{full}</p>', summary)
            self.assertIn(f'<p class="benchmark-claim">{first}</p>', block)
            self.assertNotIn(full, block)
            # 5 (the older hosted tables' captions) lapsed with the tables. Markers: the C1 heading and HeOCR's row.
            heading = output.split('id="p-mod-open"', 1)[1].split("</h3>", 1)[0]
            self.assertIn('href="#p-mod-open-filtered-pooled-reference-note"', heading)
            self.assertIn('data-note-panel="p-mod-open"', heading)
            for table_id in (i for i in tables if re.match(r"p-mod-open-(all|filtered)-", i)):
                self.assertIn(f'id="{table_id}-reference-note">{builder.e(t["c1_reference_note"])}</p>',
                              table_block(output, table_id))
            verdict_text = builder.e(builder.page_text(lang, verdict, builder.C1_HE))
            if not t["show_verdict"]:  # the Hebrew page drops the registered-verdict note (owner review)
                self.assertNotIn(verdict_text, output)
                self.assertNotIn("benchmark-note-mark", re.search(r'<tr class="ours">.*?</tr>', summary).group(0))
                return
            for table_id in (i for i in tables if re.match(r"p-mod-open-(all|filtered)-", i)):
                block = table_block(output, table_id)
                ours = re.search(r'<tr class="ours"><th scope="row">.*?</th>', block).group(0)
                mark = re.search(r'href="#([^"]+)"', ours.split("</a>", 1)[1]).group(1)
                self.assertIn(verdict_text, block.split(f'<li id="{mark}" class="note">', 1)[1].split("</li>", 1)[0])
            self.assertRegex(summary, r'<tr class="ours">.*?<sup class="benchmark-note-mark">')
            self.assertIn(verdict_text, summary)

    def test_top_legend_is_one_line_with_its_text_collapsed(self):
        for lang in builder.T:
            output = published_page(lang)
            head = output.split('class="reader-access-legend reader-access-compact"', 1)[1].split("</details></div>", 1)[0]
            line, boxed = head.split('<details class="benchmark-notes benchmark-notes-legend">', 1)
            self.assertIn(f"<summary>{reader_access.SUMMARY_TITLE[lang]}</summary>", boxed)
            self.assertEqual(line.count("<li>"), 5)
            for key in ("best", "best_open"):
                explanation = reader_access.NEUTRAL[lang][key]
                self.assertNotIn(explanation, line)
                self.assertIn(explanation, boxed)
            for kind in reader_access.KINDS:
                self.assertIn(reader_access.LEGEND[lang][kind], boxed)
                self.assertNotIn(reader_access.LEGEND[lang][kind], line)
            self.assertEqual(PageText(output).open_notes, [])

    def test_unified_v4_adds_no_visible_per_set_cell(self):
        import build_benchmarks as site
        unified = release.load_unified(site.UNIFIED, site.UNIFIED_SHA256)
        added = [row for row in unified["readers"] if "cell_note" in row]      # the four rows v4 changed
        self.assertEqual(len(added), 4)
        for lang in builder.T:
            block = published_page(lang).split('id="unified"', 1)[1].split("</section>", 1)[0]
            for row in added:
                self.assertNotIn(f'{row["modern_print_cer"] * 100:.2f}%', block)
                self.assertNotIn(builder.e(row["cell_note"]["modern print"]), block)

    def test_one_notes_box_per_set_counting_its_notes(self):
        """Lead, 2026-11-29: one expander per set, row notes first and then the set's caveats."""
        notes = site_row_notes()
        verdict, kept = builder.split_table_notes(notes)
        for lang, t in builder.T.items():
            output = published_page(lang)
            self.assertNotIn("benchmark-notes-set", output)
            label = t["notes_count"].split(" (")[0]
            tables = re.findall(r'<div id="([^"]+)" class="benchmark-table(?: [^"]*)?">', output)
            seen = 0
            for table_id in tables:
                block = table_block(output, table_id)
                if "<details class=\"benchmark-notes " not in block:
                    continue
                seen += 1
                self.assertEqual(block.count('<details class="benchmark-notes '), 1, table_id)
                count = int(re.search(f"<summary>{re.escape(label)} \\((\\d+)\\)</summary>", block).group(1))
                body = block.split('class="benchmark-notes-body">', 1)[1]
                listed = len(re.findall(r"<li[ >]", body))
                paragraphs = len(re.findall(r'<p class="(?:note|benchmark-intro)"[ >]', body))
                self.assertEqual(count, listed + paragraphs, table_id)
                row_note = body.find(f'<li id="{table_id}-note-1"')
                if row_note >= 0:              # numbered row notes come before any caveat
                    first_caveat = re.search(r'<p class="(?:note|benchmark-intro)"', body)
                    if first_caveat:
                        self.assertLess(row_note, first_caveat.start(), table_id)
            self.assertGreaterEqual(seen, 14)
            # Between a set's table and the next set there's no second box.
            for article in re.findall(r'<article class="benchmark-result".*?</article>', output, re.S):
                shown = article.split("<div data-score-active>", 1)
                if len(shown) == 2:
                    active = shown[1].split('<details class="method benchmark-details"', 1)[0]
                    self.assertEqual(active.count('<details class="benchmark-notes '), 1)

    def test_older_hosted_tables_are_replaced_by_one_archive_line(self):
        for lang, t in builder.T.items():
            output = published_page(lang)
            for gone in ('id="p-mod-open-api', "56 images with the original scored pixels",
                         "9 images with artwork masked", "56 תמונות עם הפיקסלים המקוריים", "Haiku 4.5 hit its output",
                         "were measured separately on 56 images"):
                self.assertNotIn(gone, output)
            line = builder.archive_link(lang)
            if t["archive_line"] is None:  # the Hebrew page drops the pointer (owner review)
                self.assertEqual(line, "")
                self.assertNotIn(builder.ARCHIVE_PAGE, output)
                continue
            self.assertIn(f'href="{builder.ARCHIVE_PAGE}"', line)
            for table_id in re.findall(r'<div id="(p-mod-open-[^"]+)" class="benchmark-table', output):
                self.assertEqual(table_block(output, table_id).count(line), 1, table_id)
            # The unified row whose reason speaks of another input scope says where those runs are kept.
            unified = output.split('id="unified"', 1)[1].split("</section>", 1)[0]
            boxed = [item for item in re.findall(r'<li id="unified-note-\d+" class="note">.*?</li>', unified)
                     if line in item]
            self.assertEqual(len(boxed), 1)
            self.assertIn("Claude Haiku 4.5", boxed[0])

    def test_archived_snapshot_is_the_old_page_with_a_banner_and_noindex(self):
        import build_archive_snapshot as archive
        import build_benchmarks as site
        root = Path(site.__file__).resolve().parents[1]
        for path, (original, _) in archive.PAGES.items():
            page = (root / path).read_text(encoding="utf-8")
            old = archive.source(original)
            self.assertEqual(page.count(archive.ROBOTS), 1)
            self.assertEqual(page.count('class="archive-banner"'), 1)
            self.assertIn(archive.BANNER_TEXT + '<a href="../benchmarks.html"', page)
            # The rows it exists to keep, and the same visible text apart from the banner.
            for anchor in ("p-mod-open-api-scores-original-pooled", "p-mod-open-api-scores-masked-pooled"):
                self.assertIn(f'id="{anchor}"', page)
            text = lambda markup: " ".join(" ".join(PageText(markup).unboxed).split())
            self.assertEqual(text(page).replace((archive.BANNER_TEXT + "benchmarks.html").strip() + " ", "", 1),
                             text(old))
            # Every relative link and asset resolves to a file in the site.
            for url in re.findall(r'\b(?:href|src)="([^"#?:]+)(?:[#?][^"]*)?"', page):
                target = (root / path).parent / url
                self.assertTrue(target.is_file() or (target / "index.html").is_file(), (path, url))
        # The live pages link to it, and no navigation does.
        for live in ("benchmarks-models.html", "en/benchmarks-models.html"):
            markup = (root / live).read_text(encoding="utf-8")
            if live == "benchmarks-models.html":  # the Hebrew page drops the pointer (owner review)
                self.assertNotIn(f'href="{builder.ARCHIVE_PAGE}"', markup)
            else:
                self.assertIn(f'href="{builder.ARCHIVE_PAGE}"', markup)
            self.assertTrue(((root / live).parent / builder.ARCHIVE_PAGE).is_file())
            self.assertNotIn("archive/", markup.split("<main", 1)[0])

    def test_google_rows_say_how_each_set_ran_them(self):
        """Lead and eval, 2026-11-29: the vendor rows carry what is needed to replicate each set's run."""
        version = "pretrained-ocr-v2.1-2024-08-07"
        for lang in builder.T:
            output = published_page(lang)
            # Google's project and processor ids are never published.
            for secret in ("projects/", "processors/", "processorVersions", "heocr-eval", "restricted"):
                self.assertNotIn(secret, output, secret)
            text = builder.GOOGLE_TEXT[lang]
            expected = {"p-mod-open-filtered-pooled": "c1", "p-mod-open-all-pooled": "c1",
                        "p-hist-open-scores-filtered-pooled": "c2", "p-hist-open-scores-all-pooled": "c2",
                        "pby-h-open-scores-pooled": "pbyh_v1", "pby-h-v0-scores-pooled": "pbyh_v0",
                        "pby-h-pointed-scores-pooled": "pointed"}
            ids = re.findall(r'<div id="([^"]+)" class="benchmark-table(?: [^"]*)?">', output)
            expected.update({i: "c1" for i in ids if re.match(r"p-mod-open-(all|filtered)-", i)})
            for table_id, set_key in expected.items():
                block = table_block(output, table_id)
                shown, noted = block.split("</thead>", 1)[1].split("</tbody>", 1)
                for row in re.findall(r'<tr(?: class="ours")?><th scope="row">.*?</th>', shown):
                    for name, product in (("<bdi>Google Cloud Vision</bdi>", "vision"),
                                          ("<bdi>Google Document AI", "docai")):
                        if name not in row:
                            continue
                        mark = re.search(r'href="#([^"]+-note-\d+)"', row)
                        self.assertIsNotNone(mark, (table_id, product))
                        item = noted.split(f'<li id="{mark.group(1)}" class="note">', 1)[1].split("</li>", 1)[0]
                        self.assertIn(builder.google_run(lang, set_key, product), item, (table_id, product))
                for product in ("vision", "docai"):
                    self.assertIn(builder.google_run(lang, set_key, product), noted, (table_id, product))
            # The modern set sent Vision over REST with no hint; the others over gRPC with a Hebrew hint.
            modern = builder.google_run(lang, "c1", "vision", markup=False)
            self.assertIn("REST (images:annotate)", modern)
            self.assertIn(text["no_hint"], modern)
            for set_key in ("c2", "pbyh_v1", "pbyh_v0", "pointed"):
                line = builder.google_run(lang, set_key, "vision", markup=False)
                self.assertIn("gRPC (Vision v1)", line)
                self.assertIn(text["hint"].format(hint="he"), line)
            for set_key in builder.GOOGLE_RUNS:
                self.assertIn("DOCUMENT_TEXT_DETECTION", builder.google_run(lang, set_key, "vision", markup=False))
                self.assertIn(version, builder.google_run(lang, set_key, "docai", markup=False))
            # The old-print run record doesn't state the imageless or human-review options, so the page doesn't either.
            self.assertNotIn("imageless", builder.google_run(lang, "c2", "docai", markup=False))
            # The unified table's two Google rows carry one line per component set.
            unified = output.split('id="unified"', 1)[1].split("</section>", 1)[0]
            for product in ("vision", "docai"):
                lines = [builder.google_run(lang, key, product) for _, key in builder.UNIFIED_RUN_SETS]
                holders = [item for item in re.findall(r'<li id="unified-note-\d+" class="note">.*?</li>', unified)
                           if all(line in item for line in lines)]
                self.assertEqual(len(holders), 1, product)

    def test_unified_loader_refuses_figures_out_of_order(self):
        import build_benchmarks as site
        import hashlib, tempfile
        from pathlib import Path
        original = json.loads(site.UNIFIED.read_bytes())
        swapped = json.loads(site.UNIFIED.read_bytes())
        swapped["readers"][0], swapped["readers"][1] = swapped["readers"][1], swapped["readers"][0]
        late = json.loads(site.UNIFIED.read_bytes())
        late["readers"].append(original["readers"][1] | {"id": "late-figure"})
        for broken in (swapped, late):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "unified.json"
                path.write_text(json.dumps(broken), encoding="utf-8")
                with self.assertRaises(ValueError):
                    release.load_unified(path, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_reader_classification_fails_closed(self):
        for name, kind in (("Tesseract heb best", "open"), ("Tessdata Fast Hebrew", "open"), ("Rivok Lite", "open"),
                           ("Rivok PaddleOCR", "open"), ("Kraken 7.2 (generic recognizer)", "open"),
                           ("PaddleOCR (CUDA)", "open"), ("Qwen3-VL-2B-Instruct MLX 4-bit", "open"),
                           ("HeOCR P-hist MEASURED v1.1 (previous)", "open"), ("Google Document AI OCR", "paid"),
                           ("Gemini (Vertex)", "paid"), ("Claude Haiku 5.5", "paid"),
                           ("Google Drive built-in OCR", "free_closed")):
            self.assertEqual(reader_access.classify(name), kind, name)
        self.assertIsNone(reader_access.classify("Some new reader"))
        with self.assertRaises(ValueError):
            reader_access.check_classified(f"<tr><th>Some new reader{UNKNOWN}</th></tr>")
        for lang in builder.T:
            legend = reader_access.legend(lang)
            for kind in reader_access.KINDS:
                self.assertIn(reader_access.LEGEND[lang][kind], legend)
            self.assertIn("benchmark-best-open", legend)

    def test_historical_has_two_scope_choices_and_labels_api_lanes(self):
        score = {"edits": 2, "chars": 100, "word_edits": 1, "words": 10,
                 "missed_numbers": 1, "ref_numbers": 8}
        filtered = {**score, "edits": 1, "chars": 80, "word_edits": 2, "words": 8}
        historical = {
            "dataset": "Fixture historical", "leaves": 2, "regions": 3, "reference_lines": 30,
            "eligible_lines": 28, "filtered_lines": 25,
            "readers": [
                {"id": "heocr-p-hist-v1-1", "name": "Example historical model", "descriptive": False,
                 "all": score, "filtered": filtered},
                {"id": "example-api", "name": "Example historical API", "descriptive": True,
                 "all": score, "filtered": score},
            ],
        }
        for lang, t in builder.T.items():
            output = builder.page(lang, release.validate(example()), historical=historical)
            self.assertIn(f'<a href="#p-hist-open">{t["historical"]}</a>', output)
            panel = output.split('id="p-hist-open"', 1)[1].split("</article>", 1)[0]
            default, fallback = panel.split('id="p-hist-open-scores-alternatives"', 1)
            self.assertEqual(default.count('<tr class="ours">'), 1)
            self.assertEqual(fallback.count('<tr class="ours">'), 1)
            self.assertIn('id="p-hist-open-scores-filtered-pooled"', default)
            self.assertIn('id="p-hist-open-scores-all-pooled"', fallback)
            self.assertIn(f'<a href="{builder.HISTORICAL_MODEL}"><bdi>HeOCR P-hist MEASURED v1.1</bdi></a>', default)
            self.assertIn('<bdi dir="ltr">2 / 8</bdi>', default)
            self.assertIn('<bdi dir="ltr">1 / 10</bdi>', fallback)
            self.assertIn(f'<bdi>Example historical API</bdi>{UNKNOWN}'
                          f'<small class="benchmark-reader-note">{t["descriptive"]}</small>', panel)
            self.assertNotIn(t["metric_help"]["numbers"], panel)
            self.assertNotIn('<bdi dir="ltr">1 / 8</bdi>', panel)
            self.assertIn(t["historical_numbers_note"], panel)
            self.assertIn(t["metric_help"]["numbers"], output.split('id="p-hist-open"', 1)[0])
            if t["historical_caveat"]:
                self.assertIn(t["historical_caveat"], panel)
            else:  # the Hebrew page drops this note (owner review)
                self.assertNotIn("Rivok Full", panel)
            self.assertIn('href="methodology.html"', output)
            self.assertIn(t["region_count"].format(count=3), panel)
            self.assertIn(t["reference_count"].format(count=30), panel)
            self.assertIn(t["reading"], output)

    def test_public_phone_aliases_preserve_the_legacy_aggregate_rows(self):
        sample = example()
        data = release.validate(sample)
        for groups in sample["modern_print"]["views"].values():
            groups["iphone"] = groups.pop("phone-a")
            groups["pixel"] = groups.pop("phone-b")
        self.assertEqual(release.validate(sample), data)
        for lang in builder.T:
            output = builder.page(lang, data)
            self.assertIn('id="p-mod-open-all-phone"', output)
            self.assertIn('id="p-mod-open-filtered-phone"', output)
            self.assertNotIn("iphone", output.casefold())
            self.assertNotIn("pixel", output.casefold())

    def test_pools_each_metric_from_counts_by_reader(self):
        sample = example()
        groups = sample["modern_print"]["views"]["filtered"]
        groups["phone-a"]["readers"][0].update(edits=2, cer=release.Decimal("0.02"),
                                                     word_edits=4, wer=release.Decimal("0.08"),
                                                     missed_numbers=1)
        groups["phone-b"]["readers"][0].update(chars=300, edits=27, cer=release.Decimal("0.09"),
                                                     words=200, word_edits=40, wer=release.Decimal("0.20"),
                                                     ref_numbers=6, missed_numbers=2)
        groups["phone-b"]["readers"].reverse()
        data = release.validate(sample)
        output = builder.page("en", data)
        phone = output.split('id="p-mod-open-filtered-phone"', 1)[1].split("</table>", 1)[0]
        reader = phone.split("Example Reader 1</bdi>", 1)[1].split("</tr>", 1)[0]
        for score, fraction in (("7.25%", "29 / 400"), ("17.60%", "44 / 250"), ("37.50%", "3 / 8")):
            self.assertIn(score, reader)
            self.assertIn(fraction, reader)

    def test_layout_preview_and_pending_rights(self):
        data = release.validate(example())
        for lang in builder.T:
            layout = builder.page(lang, None)
            self.assertIn(builder.T[lang]["preview"], layout)
            self.assertNotIn('id="uc-w"', layout)
            populated = builder.page(lang, data)
            self.assertIn(builder.T[lang]["scope_pending"], populated)
            self.assertNotIn('id="uc-w"', populated)
            self.assertNotIn(builder.DATASET, populated)

    def test_rejects_missing_carrier_and_mismatched_readers(self):
        raw = example()
        del raw["modern_print"]["views"]["filtered"]["archive"]
        with self.assertRaisesRegex(ValueError, "carrier coverage"):
            release.validate(raw)
        raw = example()
        raw["readers"].append({"id": "example-other", "label": "Different fixture reader"})
        raw["modern_print"]["views"]["filtered"]["archive"]["readers"][0]["reader"] = "example-other"
        with self.assertRaisesRegex(ValueError, "reader panel"):
            release.validate(raw)

    def test_rejects_other_closed_fields(self):
        raw = example()
        raw["welfare_reports"]["metadata"] = "invented closed metadata"
        with self.assertRaisesRegex(ValueError, "closed aggregate"):
            release.validate(raw)

    def test_validates_the_file_digest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "fixture.json"
            raw = json.dumps(example()).encode("utf-8")
            path.write_bytes(raw)
            self.assertEqual(release.load(path, hashlib.sha256(raw).hexdigest()), release.validate(example()))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                release.load(path, "0" * 64)


if __name__ == "__main__":
    unittest.main()
