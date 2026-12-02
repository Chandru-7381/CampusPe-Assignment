"""Basic NON-DESTRUCTIVE security checks: passive header/cookie inspection only."""
import pytest
import requests
from config import BASE_URL
from helpers import settle

HDR = {"User-Agent": "CampusPe-QA-Automation/1.0 (internship assignment)"}


@pytest.fixture(scope="module")
def home_resp():
    return requests.get(BASE_URL, headers=HDR, timeout=20)


@pytest.mark.parametrize("header", ["Strict-Transport-Security", "X-Content-Type-Options",
                                    "Content-Security-Policy", "Referrer-Policy"])
def test_security_headers(home_resp, header):
    """TC-SEC-01 | Recommended security header present | Header set on home response | non-functional"""
    assert header in home_resp.headers, f"Missing {header}"


def test_clickjacking_protection(home_resp):
    """TC-SEC-02 | Clickjacking protection | X-Frame-Options or CSP frame-ancestors | non-functional"""
    csp = home_resp.headers.get("Content-Security-Policy", "")
    assert "X-Frame-Options" in home_resp.headers or "frame-ancestors" in csp


def test_http_redirects_to_https():
    """TC-SEC-03 | HTTP redirects to HTTPS | 301/302/307/308 to https:// | non-functional"""
    http = BASE_URL.replace("https://", "http://")
    try:
        r = requests.get(http, headers=HDR, timeout=20, allow_redirects=False)
    except requests.RequestException:
        pytest.skip("Blocked: plain HTTP port not reachable")
    assert r.status_code in (301, 302, 307, 308) and r.headers.get("Location", "").startswith("https://")


def test_cookie_flags(home_resp):
    """TC-SEC-04 | Cookies set Secure and HttpOnly | Every Set-Cookie has both flags | non-functional"""
    cookies = home_resp.raw.headers.getlist("Set-Cookie")
    if not cookies:
        pytest.skip("Blocked: no cookies set on anonymous home request")
    bad = [c.split("=")[0] for c in cookies if "secure" not in c.lower() or "httponly" not in c.lower()]
    assert not bad, f"Cookies missing Secure/HttpOnly: {bad}"


def test_server_version_not_disclosed(home_resp):
    """TC-SEC-05 | Server/X-Powered-By do not reveal versions | No version numbers in headers | non-functional"""
    leaks = [f"{h}: {home_resp.headers[h]}" for h in ("Server", "X-Powered-By")
             if h in home_resp.headers and any(ch.isdigit() for ch in home_resp.headers[h])]
    assert not leaks, f"Version disclosure: {leaks}"


def test_no_mixed_content(page):
    """TC-SEC-06 | No mixed content on home | No http:// sub-requests on https page | non-functional"""
    insecure = []
    page.on("request", lambda r: insecure.append(r.url[:90]) if r.url.startswith("http://") else None)
    page.goto(BASE_URL, wait_until="load")
    settle(page)
    assert not insecure, f"Insecure requests: {insecure[:5]}"
