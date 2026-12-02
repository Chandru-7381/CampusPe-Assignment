# CampusPe QA Automation (Python + Playwright + pytest)

## Setup (Antigravity IDE terminal, Python 3.10+)
```
python -m venv .venv
.venv\Scripts\activate          # Windows   |   source .venv/bin/activate  (Mac/Linux)
pip install -r requirements.txt
playwright install               # downloads Chromium/Firefox/WebKit
copy .env.example .env           # cp on Mac/Linux, then add the authorized test credentials
```

## Run
```
python run_all.py                    # Chromium only
python run_all.py --all-browsers     # cross-browser: Chromium + Firefox + WebKit
pytest tests/test_02_auth.py -v      # a single module
```

## Output (reports/)
- CampusPe_QA_Report.xlsx : test plan, test cases, execution results, draft bugs, crawl, API inventory
- QA_Summary.md           : edit and finish with your own recommendations
- pytest_report.html      : execution report
- evidence/               : screenshots (failures + responsive views)

## Rules followed
Pre-prod only, synthetic data, read-only API calls, no load testing, no job applications, skipped = Blocked.

## Still manual (do these yourself)
Exploratory/usability testing, AI recommendation accuracy, verifying/triaging each draft bug, final recommendations.
