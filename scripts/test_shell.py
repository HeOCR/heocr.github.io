"""The footer is the same on every page, and one partners strip, a logo and a line each, is on the home page only."""
import re
import subprocess
import unittest
from pathlib import Path

import shell

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ("archive/", "design/", "en/archive/")        # snapshots of older pages and the brand's delivery


def tracked():
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    return [n for n in names if (ROOT / n).is_file()]


class Shell(unittest.TestCase):
    def setUp(self):
        self.pages = {n: (ROOT / n).read_text(encoding="utf-8") for n in tracked() if n.endswith(".html") and not n.startswith(FROZEN)}

    def test_every_page_has_the_shared_footer(self):
        for name, text in self.pages.items():
            if 'http-equiv="refresh"' in text:
                continue
            footer = shell.footer("en" if name.startswith("en/") else "he")
            if "/lab/" in f"/{name}":
                footer = footer.replace('href="', 'href="../')
            self.assertEqual(text.count("<footer"), 1, name)
            self.assertIn(footer.strip(), text, name)

    def test_the_strip_is_on_the_home_page_only(self):
        for name, text in self.pages.items():
            lang = "en" if name.startswith("en/") else "he"
            if name in ("index.html", "en/index.html"):
                self.assertIn(shell.partners(lang) + shell.footer(lang).strip(), text)
                self.assertEqual(text.count('class="partners"'), 1)
                for partner in shell.PARTNERS:                   # each logo is a link with its partner's name, and has a line
                    url, name_, line = partner[lang]
                    self.assertIn(f'<li><a href="{url}"><span class="partner-logo {partner["key"]}" role="img" aria-label="{name_}"></span></a><p>{line}</p></li>', text)
            else:
                self.assertNotIn('class="partners"', text, name)
            self.assertNotIn('class="thanks"', text, name)

    def test_every_logo_belongs_to_a_partner(self):
        on = [p["key"] for p in shell.PARTNERS]
        self.assertEqual(len(set(on)), 4)
        for folder in ("assets/partners", "assets/thanks"):
            for file in (ROOT / folder).iterdir():
                self.assertIn(re.split(r"[-.]", file.name)[0], on)
        css = (ROOT / "site.css").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"\.partner-logo\.(\w+)", css)), set(on))
        for start in ("\n:root {\n  --logo", '\n[data-theme="dark"] {\n  --logo'):     # one block per theme, on a line of its own
            self.assertRegex(css, re.escape(start))
        for block in re.findall(r"\n([^\n]*)\{\n  --logo", css):
            self.assertIn(block.strip(), (":root", '[data-theme="dark"]'))
        for url in re.findall(r"--logo-\w+: url\(([^)]+)\)", css):
            self.assertTrue((ROOT / url).is_file(), url)

    def test_the_second_partner_is_named_in_the_strip_and_nowhere_else(self):
        # Its logo, label, link and line are allowed; any other mention in this repository is a mistake.
        partner = shell.PARTNERS[1]
        word, label = partner["key"], partner["he"][1]
        allowed = {
            "index.html": 2, "en/index.html": 3,                    # link, class (and the English label)
            "scripts/shell.py": 4, "site.css": 6,                   # the same, in the source; the logo's size and files
        }
        for name in tracked():
            if name.startswith("assets/partners/") and re.split(r"[-.]", Path(name).name)[0] == word:
                continue
            self.assertNotIn(word, name.lower())
            text = (ROOT / name).read_bytes().decode("utf-8", "ignore").lower()
            self.assertEqual(text.count(word), allowed.get(name, 0), name)
        self.assertEqual(self.pages["index.html"].count(label), 1)


if __name__ == "__main__":
    unittest.main()
