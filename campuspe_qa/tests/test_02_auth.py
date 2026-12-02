import pytest
from config import (BASE_URL, STUDENT_EMAIL, STUDENT_PASSWORD, PROTECTED_PATHS, ADMIN_PATHS)
from helpers import (open_login, fill_credentials, submit_login, is_logged_in,
                     password_visible, settle)

NEED_CREDS = "Blocked: authorized credentials not provided (set CP_STUDENT_EMAIL/PASSWORD in .env)"


def _login_form_or_skip(page):
    if not open_login(page):
        pytest.skip("Blocked: no password-based login form found (OTP/SSO login? adjust helpers.py)")


def test_login_form_present(page):
    """TC-AUTH-01 | Login form is reachable | Email/username and password fields visible | positive"""
    _login_form_or_skip(page)
    assert password_visible(page)


def test_password_is_masked(page):
    """TC-AUTH-02 | Password field is masked | input type=password | positive"""
    _login_form_or_skip(page)
    assert page.locator("input[type=password]:visible").first.get_attribute("type") == "password"


def test_empty_login_shows_validation(page):
    """TC-AUTH-03 | Submit empty login form | Not logged in and a validation message is shown | negative"""
    _login_form_or_skip(page)
    submit_login(page)
    assert not is_logged_in(page)
    feedback = (page.locator("input:invalid").count() > 0 or
                page.locator("[role=alert], [class*=error i], [class*=invalid i], [class*=toast i]").count() > 0)
    assert feedback, "No visible validation feedback for empty submission"


def test_invalid_credentials_rejected(page):
    """TC-AUTH-04 | Login with synthetic invalid credentials | Rejected, no 5xx, error shown | negative"""
    _login_form_or_skip(page)
    errors5xx = []
    page.on("response", lambda r: errors5xx.append((r.url, r.status)) if r.status >= 500 else None)
    fill_credentials(page, "qa.invalid.user@example.com", "WrongPass#123")
    submit_login(page)
    assert not is_logged_in(page), "Logged in with invalid credentials!"
    assert not errors5xx, f"Server errors: {errors5xx}"
    assert page.locator("text=/invalid|incorrect|wrong|not found|failed|error/i").count() > 0, \
        "No clear error message shown"


@pytest.mark.parametrize("payload", ["' OR '1'='1", "<b>qa</b>", "a" * 300 + "@example.com"],
                         ids=["sqli-string", "html-string", "long-300"])
def test_malformed_input_handled(page, payload):
    """TC-AUTH-05 | Login with malformed/boundary input | No login, no 5xx, no crash | boundary"""
    _login_form_or_skip(page)
    bad = []
    page.on("response", lambda r: bad.append(r.status) if r.status >= 500 else None)
    fill_credentials(page, payload, "x")
    submit_login(page)
    assert not is_logged_in(page)
    assert not bad, f"5xx on malformed input: {bad}"


def test_protected_routes_require_login(page):
    """TC-AUTH-06 | Access private pages while logged out | Redirected to login / 401 / 403 / 404 | negative"""
    leaked = []
    for path in PROTECTED_PATHS:
        r = page.goto(BASE_URL + path, wait_until="domcontentloaded")
        settle(page)
        ok = (r is None or r.status in (401, 403, 404) or password_visible(page)
              or page.url.rstrip("/") != (BASE_URL + path).rstrip("/"))
        if not ok:
            leaked.append(path)
    assert not leaked, f"Private pages reachable without login: {leaked}"


def test_valid_login(page):
    """TC-AUTH-07 | Login with authorized account | Authenticated session (logout visible) | positive"""
    if not STUDENT_EMAIL:
        pytest.skip(NEED_CREDS)
    _login_form_or_skip(page)
    fill_credentials(page, STUDENT_EMAIL, STUDENT_PASSWORD)
    submit_login(page)
    assert is_logged_in(page), "Login did not result in an authenticated state"


def test_session_persists_and_logout(page):
    """TC-AUTH-08 | Session persists on reload and logout ends it | Reload stays logged in; logout returns to public state | e2e"""
    if not STUDENT_EMAIL:
        pytest.skip(NEED_CREDS)
    _login_form_or_skip(page)
    fill_credentials(page, STUDENT_EMAIL, STUDENT_PASSWORD)
    submit_login(page)
    assert is_logged_in(page)
    page.reload()
    settle(page)
    assert is_logged_in(page), "Session lost on reload"
    page.locator("text=/log ?out|sign ?out/i").first.click()
    settle(page)
    assert not is_logged_in(page), "Still logged in after logout"


def test_student_cannot_open_admin_areas(page):
    """TC-AUTH-09 | Role check: student opens admin/employer URLs | 401/403/404 or redirect away | negative"""
    if not STUDENT_EMAIL:
        pytest.skip(NEED_CREDS)
    _login_form_or_skip(page)
    fill_credentials(page, STUDENT_EMAIL, STUDENT_PASSWORD)
    submit_login(page)
    assert is_logged_in(page)
    exposed = []
    for path in ADMIN_PATHS:
        r = page.goto(BASE_URL + path, wait_until="domcontentloaded")
        settle(page)
        ok = (r is None or r.status in (401, 403, 404)
              or page.url.rstrip("/") != (BASE_URL + path).rstrip("/"))
        if not ok:
            exposed.append(path)
    assert not exposed, f"Possible privilege issue, student can open: {exposed}"
