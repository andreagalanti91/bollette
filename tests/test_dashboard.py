"""Dashboard: generazione e controllo nel browser (approccio della skill webapp-testing)."""
import glob
import os

import pytest

from bollette import dashboard

PII = ["IT001E", "04180000104155", "900305647779", "691432963", "GALANTI", "LIBERTA"]


@pytest.fixture(scope="module")
def html_file(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "index.html"
    dashboard.genera(str(out))
    return out


def test_nessun_dato_personale(html_file):
    html = html_file.read_text(encoding="utf-8").upper()
    assert not [p for p in PII if p.upper() in html]


def test_struttura_accessibile(html_file):
    html = html_file.read_text(encoding="utf-8")
    assert html.count("<h1") == 1 and 'lang="it"' in html and 'name="robots" content="noindex' in html
    assert "user-scalable=no" not in html and "maximum-scale" not in html


def _chromium():
    exe = os.environ.get("CHROMIUM_PATH") or next(iter(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome")), None)
    return {"executable_path": exe} if exe else {}


@pytest.mark.parametrize("larghezza", [360, 390, 1280])
def test_rendering_nel_browser(html_file, larghezza):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch(**_chromium())
        page = browser.new_page(viewport={"width": larghezza, "height": 800})
        errori = []
        page.on("pageerror", lambda e: errori.append(str(e)))
        page.goto(html_file.as_uri())
        assert not errori
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "scorrimento orizzontale"
        assert page.locator(".grade[aria-label]").count() >= 2
        assert page.locator("h2.cn").count() >= 2
        browser.close()
