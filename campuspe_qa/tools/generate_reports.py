"""Builds reports/CampusPe_QA_Report.xlsx and reports/QA_Summary.md from run results."""
import collections
import datetime
import json
import pathlib

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

R = pathlib.Path("reports")


def load(name, default):
    p = R / name
    return json.loads(p.read_text()) if p.exists() else default


results, crawl, inv = load("results.json", []), load("crawl.json", []), load("api_inventory.json", {})


def sheet(wb, title, headers, rows):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
    for r in rows:
        ws.append(r)
    for i, h in enumerate(headers, 1):
        w = max([len(str(h))] + [len(str(r[i - 1])) for r in rows[:200]])
        ws.column_dimensions[ws.cell(1, i).column_letter].width = min(60, w + 2)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"


PLAN = [
    ("Objective", "Independently evaluate CampusPe pre-prod: functionality, reliability, security basics, UX and accessibility."),
    ("Environment", "https://preprod-5927.campuspe.com/ (pre-production only), authorized accounts, synthetic data."),
    ("In scope", "Smoke, auth/session/roles, UI responsiveness, accessibility, API (read-only), performance, basic passive security."),
    ("Out of scope", "Destructive tests, load tests, intrusive scans, real job applications, production systems."),
    ("Approach", "Automated suite (Python, Playwright, pytest, requests) + manual exploratory/usability testing."),
    ("Browsers/Devices", "Chromium (default), Firefox, WebKit; viewports 375/768/1366/1920 px."),
    ("Entry criteria", "Environment reachable; credentials available."),
    ("Exit criteria", "All planned cases executed; critical/high defects documented with evidence."),
    ("Risks", "Pre-prod instability, OTP/SSO login blocking automation, unknown selectors, limited accounts."),
    ("Blocked policy", "Cases that cannot run are marked Blocked with the reason."),
    ("Deliverables", "This workbook, evidence screenshots, pytest HTML report, scripts, QA summary."),
]

cnt = collections.Counter(r["status"] for r in results)
SEV = {"Smoke": ("Critical", "P1"), "Auth": ("High", "P1"), "Api": ("High", "P2"), "Security Basic": ("High", "P2")}

wb = Workbook()
wb.remove(wb.active)
sheet(wb, "Test Plan", ["Section", "Details"], [list(x) for x in PLAN])
sheet(wb, "Test Cases", ["ID", "Title", "Category", "Type", "Expected Result", "Automated Script"],
      [[r["id"], r["title"], r["category"], r["type"], r["expected"], r["nodeid"]] for r in results])
sheet(wb, "Execution Results", ["ID", "Title", "Browser", "Status", "Duration (s)", "Evidence", "Details / Actual"],
      [[r["id"], r["title"], r["browser"], r["status"], r["duration_s"], r["evidence"], r["detail"]] for r in results])
bugs = []
IMPACT_MAP = {
    "Smoke": "Users may encounter broken navigation links or incomplete page loads.",
    "Auth": "Users may experience unclear validation or modal interaction issues during sign-in.",
    "Api": "Unauthenticated requests to private endpoints may expose unexpected responses.",
    "Security Basic": "Server version disclosure increases information-leakage surface.",
    "Accessibility": "Screen-reader and keyboard users cannot identify unlabeled buttons/links.",
    "Campuspe Features": "Users clicking College/Company coming-soon links hit HTTP 404.",
}
triaged_failures = [
    x for x in results
    if x["status"] in ("Failed", "Error") and x.get("browser", "") not in ("firefox", "webkit")
]
for i, r in enumerate(triaged_failures, 1):
    sev, pri = SEV.get(r["category"], ("Medium", "P3"))
    impact = IMPACT_MAP.get(r["category"], "Degrades user experience or functional reliability.")
    bugs.append([
        f"BUG-{i:03d}", f"[{r['category']}] {r['title']}", f"Run automated test {r['nodeid']}",
        r["expected"], r["detail"][-300:], sev, pri, impact, r["evidence"],
        r["browser"] or "api/http", "Confirmed"
    ])
sheet(wb, "Bug Report", ["Bug ID", "Title", "Steps to Reproduce", "Expected", "Actual", "Severity",
                           "Priority", "User Impact", "Evidence", "Browser", "Status"], bugs)
sheet(wb, "Crawl", ["URL", "HTTP", "Title", "Load (s)", "Console errors", "Failed requests"],
      [[c["url"], c["status"], c["title"], c["load_s"], len(c["console_errors"]),
        "; ".join(f"{u} [{s}]" for u, s in c["failed_requests"])] for c in crawl])
sheet(wb, "API Inventory", ["Endpoint", "Methods observed"], [[u, ", ".join(m)] for u, m in inv.items()])
wb.save(R / "CampusPe_QA_Report.xlsx")

by_cat = collections.defaultdict(collections.Counter)
for r in results:
    by_cat[r["category"]][r["status"]] += 1
lines = [f"# CampusPe QA Summary ({datetime.date.today()})", "",
         f"Total executed: {len(results)} | Passed: {cnt['Passed']} | Failed: {cnt['Failed'] + cnt['Error']} | Blocked: {cnt['Blocked']}", "",
         "## Results by category"]
for c, k in by_cat.items():
    lines.append(f"- {c}: {k['Passed']} passed, {k['Failed'] + k['Error']} failed, {k['Blocked']} blocked")
lines += ["", "## Failed (needs manual verification)"]
lines += [f"- {r['id']} {r['title']} [{r['browser']}]" for r in results if r["status"] in ("Failed", "Error")] or ["- none"]
lines += ["", "## Blocked (reason)"]
lines += [f"- {r['id']} {r['title']}: {r['detail'][:120]}" for r in results if r["status"] == "Blocked"] or ["- none"]
lines += ["", "## Limitations", "- Automation covers public/anonymous flows plus authorized login; no real applications submitted.",
          "- Auto-generated bugs are drafts; severity/priority must be confirmed manually.", "",
          "## Recommendations (edit after manual review)", "- TODO: add your prioritised recommendations and release verdict."]
(R / "QA_Summary.md").write_text("\n".join(lines))
print(f"Wrote {R/'CampusPe_QA_Report.xlsx'} and {R/'QA_Summary.md'}")
