"""API tests - READ-ONLY (GET/OPTIONS). Endpoints come from reports/discovered_apis.json (crawler)."""
import json
import pathlib
import re
import time

import pytest
import requests
from config import BASE_URL, API_LOGIN_PATH, STUDENT_EMAIL, STUDENT_PASSWORD

HDR = {"User-Agent": "CampusPe-QA-Automation/1.0 (internship assignment)", "Accept": "application/json"}
PRIVATE = re.compile(r"profile|/me\b|account|dashboard|application|resume|notification|admin", re.I)
LEAK = re.compile(r"traceback|sqlstate|stack ?trace|at .+\(.+\.js:\d+|mongoerror|exception in", re.I)


def _load():
    p = pathlib.Path("reports/discovered_apis.json")
    return json.loads(p.read_text()) if p.exists() else []


APIS = _load()
ID = lambda u: re.sub(r"^https?://[^/]+", "", u)[:60]


@pytest.mark.parametrize("api", APIS, ids=ID)
def test_status_and_latency(api):
    """TC-API-01 | GET endpoint status and latency | Status < 500 and response < 3s | positive"""
    t = time.time()
    r = requests.get(api, headers=HDR, timeout=30)
    dt = time.time() - t
    assert r.status_code < 500, f"{r.status_code}"
    assert dt < 3, f"Slow: {dt:.2f}s"


@pytest.mark.parametrize("api", APIS, ids=ID)
def test_json_valid(api):
    """TC-API-02 | JSON responses are well-formed | Body parses as JSON | positive"""
    r = requests.get(api, headers=HDR, timeout=30)
    if "json" not in r.headers.get("content-type", ""):
        pytest.skip("Blocked: endpoint does not return JSON")
    r.json()


@pytest.mark.parametrize("api", APIS, ids=ID)
def test_no_error_detail_leak(api):
    """TC-API-03 | Responses do not leak stack traces | No internal error details in body | negative"""
    r = requests.get(api, headers=HDR, timeout=30)
    assert not LEAK.search(r.text[:5000]), "Possible internal error detail exposed"


@pytest.mark.parametrize("api", APIS, ids=ID)
def test_private_endpoints_need_auth(api):
    """TC-API-04 | Private-looking endpoints reject anonymous calls | 401/403/404 without token | negative"""
    if not PRIVATE.search(api):
        pytest.skip("Blocked: endpoint looks public; nothing to assert")
    r = requests.get(api, headers=HDR, timeout=30)
    assert r.status_code in (401, 403, 404), f"Anonymous access returned {r.status_code} (verify manually)"


@pytest.mark.parametrize("api", APIS, ids=ID)
@pytest.mark.parametrize("q", ["page=-1", "limit=0", "limit=999999", "page=abc"])
def test_boundary_query_params(api, q):
    """TC-API-05 | Boundary/invalid query parameters | Handled with 2xx/4xx, never 5xx | boundary"""
    sep = "&" if "?" in api else "?"
    r = requests.get(f"{api}{sep}{q}", headers=HDR, timeout=30)
    assert r.status_code < 500, f"{q} -> {r.status_code}"


@pytest.mark.parametrize("api", APIS, ids=ID)
def test_response_shape_consistent(api):
    """TC-API-06 | Two identical calls return same structure | Same top-level keys | edge"""
    a, b = requests.get(api, headers=HDR, timeout=30), requests.get(api, headers=HDR, timeout=30)
    try:
        ja, jb = a.json(), b.json()
    except ValueError:
        pytest.skip("Blocked: not JSON")
    if isinstance(ja, dict) and isinstance(jb, dict):
        assert set(ja) == set(jb), "Top-level keys differ between identical calls"
    assert a.status_code == b.status_code


@pytest.mark.parametrize("api", APIS[:5], ids=ID)
def test_cors_not_reflecting_arbitrary_origin(api):
    """TC-API-07 | CORS does not allow arbitrary origin with credentials | No reflected evil origin + credentials | negative"""
    r = requests.get(api, headers={**HDR, "Origin": "https://evil.example.com"}, timeout=30)
    acao = r.headers.get("Access-Control-Allow-Origin", "")
    cred = r.headers.get("Access-Control-Allow-Credentials", "").lower() == "true"
    assert not (cred and acao in ("*", "https://evil.example.com")), f"ACAO={acao}, credentials=true"


def test_api_login_invalid_rejected():
    """TC-API-08 | API login with invalid credentials | 4xx (not 5xx, not 200 with token) | negative"""
    if not API_LOGIN_PATH:
        pytest.skip("Blocked: CP_API_LOGIN_PATH not provided")
    r = requests.post(BASE_URL + API_LOGIN_PATH, json={"email": "qa.invalid@example.com", "password": "WrongPass#1"}, timeout=30)
    assert 400 <= r.status_code < 500, f"Got {r.status_code}"


def test_api_login_valid():
    """TC-API-09 | API login with authorized account | 2xx and token/session returned | positive"""
    if not (API_LOGIN_PATH and STUDENT_EMAIL):
        pytest.skip("Blocked: API login path or credentials not provided")
    r = requests.post(BASE_URL + API_LOGIN_PATH, json={"email": STUDENT_EMAIL, "password": STUDENT_PASSWORD}, timeout=30)
    assert r.status_code == 200 and (("token" in r.text.lower()) or r.cookies), "No token/session in response"
