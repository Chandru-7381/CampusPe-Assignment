import pytest
from config import BASE_URL
from helpers import settle

VIEWPORTS = [("mobile", 375, 667), ("tablet", 768, 1024), ("laptop", 1366, 768), ("desktop", 1920, 1080)]


@pytest.mark.parametrize("name,w,h", VIEWPORTS)
def test_no_horizontal_overflow(page, browser_name, name, w, h):
    """TC-UI-01 | Responsive layout has no horizontal scroll | scrollWidth <= viewport width | non-functional"""
    page.set_viewport_size({"width": w, "height": h})
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    page.screenshot(path=f"reports/evidence/home_{name}_{browser_name}.png", full_page=True)
    sw = page.evaluate("document.documentElement.scrollWidth")
    assert sw <= w + 1, f"Horizontal overflow at {w}px: scrollWidth={sw}"


def test_viewport_meta_present(page):
    """TC-UI-02 | Viewport meta tag exists for mobile | meta[name=viewport] present | non-functional"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    assert page.locator("meta[name=viewport]").count() == 1


def test_images_not_broken(page):
    """TC-UI-03 | No broken images on home | All loaded images have naturalWidth > 0 | positive"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    settle(page, 4000)
    broken = page.evaluate("[...document.images].filter(i=>i.complete&&i.naturalWidth===0).map(i=>i.src)")
    assert not broken, f"Broken images: {broken[:5]}"


def test_unknown_url_handled_gracefully(page):
    """TC-UI-04 | Non-existent URL shows a friendly not-found page | 404 or 'not found' UI, no stack trace | negative"""
    r = page.goto(BASE_URL + "/qa-this-page-does-not-exist-12345", wait_until="domcontentloaded")
    settle(page)
    body = page.inner_text("body")
    assert (r and r.status == 404) or "not found" in body.lower() or "404" in body, \
        "No 404 handling (soft-404 or blank page)"
    assert "traceback" not in body.lower() and "stack trace" not in body.lower()


def test_favicon_present(page):
    """TC-UI-05 | Favicon is defined | <link rel=icon> present | edge"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    assert page.locator("link[rel~=icon]").count() > 0, "No favicon link"
