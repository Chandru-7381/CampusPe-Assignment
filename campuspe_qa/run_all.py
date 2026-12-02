"""One command: crawl -> run tests -> build reports.
Usage: python run_all.py [--all-browsers] [--headed]"""
import os
import subprocess
import sys

os.makedirs("reports", exist_ok=True)
py = sys.executable


def run(cmd):
    print(">>", " ".join(cmd))
    return subprocess.call(cmd)


run([py, "tools/crawler.py"])
browsers = ["chromium", "firefox", "webkit"] if "--all-browsers" in sys.argv else ["chromium"]
cmd = [py, "-m", "pytest", "tests", "-v", "--html=reports/pytest_report.html", "--self-contained-html",
       "--screenshot", "only-on-failure", "--tracing", "retain-on-failure", "--output", "reports/playwright-artifacts"]
for b in browsers:
    cmd += ["--browser", b]
if "--headed" in sys.argv:
    cmd.append("--headed")
run(cmd)
run([py, "tools/generate_reports.py"])
