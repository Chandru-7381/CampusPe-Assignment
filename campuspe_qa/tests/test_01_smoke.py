import requests
from config import BASE_URL
from helpers import settle

HDR = {"User-Agent": "CampusPe-QA-Automation/1.0 (internship assignment)"}


def test_home_returns_200():
    """TC-SMK-01 | Home page responds over HTTPS | HTTP 200 and https URL | positive"""
    r = requests.get(BASE_URL, timeout=20, headers=HDR)
    assert BASE_URL.startswith("https://")
    assert r.status_code == 200, f"Got {r.status_code}"


def test_home_renders(page, console_errors):
    """TC-SMK-02 | Home page renders title and content | Non-empty title and >100 chars of text | positive"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    assert page.title().strip(), "Empty <title>"
    assert len(page.inner_text("body").strip()) > 100, "Page body looks empty"


def test_no_console_errors_on_home(page, console_errors):
    """TC-SMK-03 | No JavaScript console errors on home | Zero console/page errors | non-functional"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    assert not console_errors, f"{len(console_errors)} console errors: {console_errors[:3]}"


def test_navigation_links_resolve(page):
    """TC-SMK-04 | Header/nav links resolve | All same-site nav links return < 400 | positive"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    hrefs = page.eval_on_selector_all("nav a[href], header a[href]", "els=>els.map(e=>e.href)")
    links = sorted({h.split("#")[0] for h in hrefs
                    if h.startswith(BASE_URL) and "logout" not in h.lower()})[:15]
    bad = []
    for h in links:
        try:
            s = requests.get(h, timeout=20, headers=HDR).status_code
            if s >= 400:
                bad.append((h, s))
        except Exception as e:
            bad.append((h, str(e)[:60]))
    assert not bad, f"Broken nav links: {bad}"


def test_reload_is_stable(page):
    """TC-SMK-05 | Page reload keeps content | Title identical after reload | edge"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    t1 = page.title()
    page.reload()
    settle(page)
    assert page.title() == t1
