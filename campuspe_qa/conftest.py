"""pytest plumbing: records results for the Excel report + screenshot on failure.
Docstring convention for each test (first line):
    TC-ID | Title | Expected result | Type (positive/negative/boundary/edge/e2e/non-functional)
Skipped tests are reported as BLOCKED (assignment requirement)."""
import json
import pathlib
import re

import pytest
from config import BASE_URL

REPORTS = pathlib.Path("reports")
EVIDENCE = REPORTS / "evidence"
EVIDENCE.mkdir(parents=True, exist_ok=True)
RESULTS = []


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture
def console_errors(page):
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(str(e)))
    return errs


def _parse_doc(doc):
    first = (doc or "").strip().splitlines()[0] if (doc or "").strip() else ""
    parts = [p.strip() for p in first.split("|")] + [""] * 4
    return parts[:4]


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if not (rep.when == "call" or (rep.when == "setup" and (rep.skipped or rep.failed))):
        return
    detail, shot = "", ""
    if rep.skipped:
        status = "Blocked"
        lr = rep.longrepr
        detail = str(lr[2]) if isinstance(lr, tuple) else str(lr)
    elif rep.failed:
        status = "Failed" if rep.when == "call" else "Error"
        detail = rep.longreprtext[-700:]
        page = item.funcargs.get("page")
        if page:
            try:
                name = re.sub(r"[^A-Za-z0-9_.-]+", "_", item.nodeid)[-120:]
                shot = str(EVIDENCE / f"FAIL_{name}.png")
                page.screenshot(path=shot, full_page=True)
            except Exception:
                shot = ""
    else:
        status = "Passed"
    tc_id, title, expected, ttype = _parse_doc(item.function.__doc__)
    cat = item.module.__name__.split("_", 2)[-1].replace("_", " ").title()
    RESULTS.append({
        "id": tc_id or item.name, "title": title or item.name, "expected": expected,
        "type": ttype, "category": cat, "status": status, "detail": detail,
        "duration_s": round(rep.duration, 2), "evidence": shot,
        "browser": item.funcargs.get("browser_name", ""), "nodeid": item.nodeid,
    })


def pytest_sessionfinish(session, exitstatus):
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "results.json").write_text(json.dumps(RESULTS, indent=2))
