"""Shared Playwright helpers (login discovery, form filling)."""
from config import BASE_URL, LOGIN_PATHS

SUBMIT = ("button[type=submit], input[type=submit], button:has-text('Login'), "
          "button:has-text('Log in'), button:has-text('Sign in'), button:has-text('Sign In')")
LOGIN_LINK = ("a:has-text('Login'), a:has-text('Log in'), a:has-text('Sign in'), "
              "button:has-text('Login'), button:has-text('Sign in'), button:has-text('Sign In')")
EMAIL_FIELD = ("input[type=email], input[name*=email i], input[name*=user i], "
               "input[placeholder*=email i], input[type=text]")


def settle(page, timeout=8000):
    try:
        page.wait_for_load_state("networkidle", timeout=timeout)
    except Exception:
        pass


def password_visible(page):
    return page.locator("input[type=password]:visible").count() > 0


def open_login(page):
    """Try to reach a login form. Returns True if a password field is visible."""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    settle(page)
    if password_visible(page):
        return True
    link = page.locator(LOGIN_LINK).first
    if link.count():
        try:
            link.click(timeout=5000)
            settle(page)
        except Exception:
            pass
        if password_visible(page):
            return True
    for path in LOGIN_PATHS:
        r = page.goto(BASE_URL + path, wait_until="domcontentloaded")
        settle(page)
        if r and r.status < 400 and password_visible(page):
            return True
    return False


def fill_credentials(page, email, password):
    page.locator(EMAIL_FIELD + ":visible").first.fill(email)
    page.locator("input[type=password]:visible").first.fill(password)


def submit_login(page):
    page.locator(SUBMIT + ":visible").first.click()
    settle(page)


def is_logged_in(page):
    return (not password_visible(page)) and \
        page.locator("text=/log ?out|sign ?out/i").count() > 0
