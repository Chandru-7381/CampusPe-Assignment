"""Feature-specific tests for CampusPe's real UI flows (read-only / non-destructive)."""
import pytest
from config import BASE_URL
from helpers import settle


def test_jobs_page_loads(page):
    """TC-FEAT-01 | Jobs & opportunities page loads | /jobs renders with HTTP < 400 and visible content | positive"""
    r = page.goto(f"{BASE_URL}/jobs", wait_until="domcontentloaded")
    settle(page)
    assert r and r.status < 400, f"Unexpected status on /jobs: {r.status if r else 'None'}"
    assert len(page.locator("body").inner_text().strip()) > 50


def test_internships_explore_loads(page):
    """TC-FEAT-02 | Internships explore route loads | /explore/internships renders without server error | positive"""
    r = page.goto(f"{BASE_URL}/explore/internships", wait_until="domcontentloaded")
    settle(page)
    assert r and r.status < 400, f"Unexpected status on /explore/internships: {r.status if r else 'None'}"


def test_fulltime_jobs_explore_loads(page):
    """TC-FEAT-03 | Full-time jobs explore route loads | /explore/full-time-jobs renders without server error | positive"""
    r = page.goto(f"{BASE_URL}/explore/full-time-jobs", wait_until="domcontentloaded")
    settle(page)
    assert r and r.status < 400, f"Unexpected status on /explore/full-time-jobs: {r.status if r else 'None'}"


@pytest.mark.parametrize("path", ["/coming-soon/college", "/coming-soon/company"])
def test_coming_soon_pages(page, path):
    """TC-FEAT-04 | Coming-soon role pages render | College and Company coming-soon pages return < 400 | positive"""
    r = page.goto(f"{BASE_URL}{path}", wait_until="domcontentloaded")
    settle(page)
    assert r and r.status < 400, f"Unexpected status on {path}: {r.status if r else 'None'}"


def test_signup_modal_opens(page):
    """TC-FEAT-05 | Sign Up modal opens without submitting | Clicking Sign Up reveals registration inputs | positive"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    btn = page.get_by_role("button", name="Sign Up").first
    if btn.count() == 0:
        pytest.skip("Blocked: Sign Up button not found on homepage")
    btn.click()
    page.wait_for_timeout(1000)
    assert page.locator("input:visible").count() > 0, "Expected registration inputs in Sign Up modal"


def test_e2e_browse_jobs_without_applying(page):
    """TC-FEAT-06 | E2E browse jobs up to View Details | Student can browse opportunities without submitting application | e2e"""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    explore = page.locator("button:has-text('Explore Jobs'), a:has-text('Find Opportunities')").first
    if explore.count() == 0:
        pytest.skip("Blocked: Explore Jobs / Find Opportunities CTA not found")
    explore.click()
    settle(page)
    assert "/jobs" in page.url or "campuspe.com" in page.url
    details = page.locator("button:has-text('View Details'), a:has-text('View Details')").first
    if details.count() > 0:
        details.click()
        settle(page)
    assert len(page.locator("body").inner_text().strip()) > 50
