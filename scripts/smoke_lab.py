"""Optional headless QA and tab screenshots. Serve the site root before running."""

import argparse
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright


def smoke(base, output, executable):
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=executable)
        page = browser.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on(
            "response", lambda r: errors.append(r.url) if r.url.startswith(base) and r.status >= 400 else None
        )
        for lang, prefix in (("en", "en/"), ("he", "")):
            page.goto(urljoin(base, prefix + "lab/"))
            page.evaluate("document.fonts.ready")
            tabs = page.get_by_role("tab").all()
            assert len(tabs) >= 9
            assert page.locator("html").get_attribute("lang") == lang
            assert page.locator("html").get_attribute("dir") == ("ltr" if lang == "en" else "rtl")
            for width, dark in [(1320, False), (360, True), (768, False)]:
                page.set_viewport_size({"width": width, "height": 960})
                if (page.locator("html").get_attribute("data-theme") == "dark") != dark:
                    page.locator("[data-theme-toggle]").click()
                assert (page.locator("html").get_attribute("data-theme") == "dark") == dark
                for tab in tabs:
                    tab.click()
                    track = tab.get_attribute("id")[4:]
                    assert tab.get_attribute("aria-selected") == "true"
                    assert page.locator(".lang-toggle a").get_attribute("href").endswith("#" + track)
                    assert tab.evaluate("""tab => {
                        const r = tab.getBoundingClientRect(), strip = tab.parentElement.getBoundingClientRect();
                        return r.left >= strip.left - 1 && r.right <= strip.right + 1;
                    }""")
                    if output and width in (1320, 360):
                        output.mkdir(parents=True, exist_ok=True)
                        page.mouse.move(0, 0)
                        page.evaluate("window.scrollTo(0,0)")
                        height = page.evaluate("document.documentElement.scrollHeight")
                        page.set_viewport_size({"width": width, "height": height})
                        page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
                        page.screenshot(path=output / f"{lang}-{width}-{track}.png")
                        page.set_viewport_size({"width": width, "height": 960})
                    for variant in page.locator("[data-view]:visible").all() or [None]:
                        if variant:
                            variant.click()
                        article = page.locator("article:visible")
                        assert article.count() == 1
                        assert article.locator("svg g").count() >= 2
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        assert article.locator(".node").evaluate_all(
                            "items => items.every(n => n.scrollWidth <= n.clientWidth + 1)"
                        )
                        node = article.locator(".node").first
                        node.hover()
                        assert node.get_attribute("data-info") in article.locator(".readout").text_content()
                        node.click()
                        assert node.get_attribute("aria-pressed") == "true"
                        assert article.locator(".lit").count() >= 3
                        node.click()
                    assert not errors, errors
            page.locator("#motion").click()
            assert page.locator(".lab.still").count() == 1
            page.locator(".lang-toggle a").click()
            assert page.locator("html").get_attribute("lang") != lang
            assert page.locator("#tab-mobile").get_attribute("aria-selected") == "true"
            assert page.locator("[data-view][aria-pressed=true]:visible").count() == 1
            print(lang, len(tabs), "tabs passed")
        browser.close()
    assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8000/")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--executable")
    args = parser.parse_args()
    smoke(args.base, args.output, args.executable)
