import pytest
from config import BASE_URL
from helpers import settle


@pytest.fixture
def home(page):
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    return page


def test_html_lang_attribute(home):
    """TC-A11Y-01 | <html> has lang attribute | lang is set | non-functional"""
    assert home.get_attribute("html", "lang"), "Missing lang attribute on <html>"


def test_single_h1(home):
    """TC-A11Y-02 | Page has a main heading | At least one <h1> | non-functional"""
    assert home.locator("h1").count() >= 1, "No <h1> on page"


def test_images_have_alt(home):
    """TC-A11Y-03 | Images have alt text | No <img> without alt attribute | non-functional"""
    missing = home.evaluate("[...document.images].filter(i=>!i.hasAttribute('alt')).map(i=>i.src)")
    assert not missing, f"{len(missing)} images without alt: {missing[:3]}"


def test_form_controls_labelled(home):
    """TC-A11Y-04 | Inputs have accessible labels | Each visible input has label/aria-label | non-functional"""
    bad = home.evaluate("""()=>[...document.querySelectorAll('input:not([type=hidden]),select,textarea')]
      .filter(e=>e.offsetParent!==null && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby')
        && !(e.id && document.querySelector('label[for="'+e.id+'"]')) && !e.closest('label'))
      .map(e=>e.outerHTML.slice(0,80))""")
    assert not bad, f"{len(bad)} unlabeled inputs: {bad[:3]}"


def test_buttons_and_links_have_names(home):
    """TC-A11Y-05 | Buttons/links have accessible names | No empty buttons or links | non-functional"""
    bad = home.evaluate("""()=>[...document.querySelectorAll('a[href],button')]
      .filter(e=>e.offsetParent!==null && !(e.innerText||'').trim() && !e.getAttribute('aria-label')
        && !e.getAttribute('title') && !e.querySelector('img[alt]:not([alt=""])'))
      .map(e=>e.outerHTML.slice(0,80))""")
    assert not bad, f"{len(bad)} unnamed controls: {bad[:3]}"


def test_keyboard_tab_moves_focus(home):
    """TC-A11Y-06 | Keyboard Tab moves focus to an interactive element | activeElement != body | edge"""
    home.keyboard.press("Tab")
    assert home.evaluate("document.activeElement && document.activeElement.tagName") != "BODY"


def test_axe_serious_violations(home):
    """TC-A11Y-07 | axe-core automated scan | No serious/critical violations | non-functional"""
    try:
        from axe_playwright_python.sync_playwright import Axe
    except ImportError:
        pytest.skip("Blocked: axe-playwright-python not installed")
    v = Axe().run(home).response["violations"]
    serious = [(x["id"], x["impact"], len(x["nodes"])) for x in v if x["impact"] in ("serious", "critical")]
    assert not serious, f"axe violations: {serious}"
