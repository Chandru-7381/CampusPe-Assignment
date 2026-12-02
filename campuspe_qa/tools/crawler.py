"""Read-only crawler: same-origin anchors only (no clicks/forms). Produces
reports/crawl.json, reports/discovered_apis.json (GET XHR/fetch URLs), reports/api_inventory.json."""
import json
import pathlib
import re
import sys
import time
from urllib.parse import urldefrag, urlparse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from config import BASE_URL, MAX_PAGES  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

SKIP = re.compile(r"logout|signout|delete|apply|remove|\.(pdf|zip|png|jpe?g|svg|docx?|xlsx?)(\?|$)", re.I)
R = pathlib.Path("reports")
(R / "evidence").mkdir(parents=True, exist_ok=True)


def main():
    host = urlparse(BASE_URL).netloc
    queue, seen, pages, apis = [BASE_URL + "/"], set(), [], {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(user_agent="CampusPe-QA-Automation/1.0 (internship assignment)")
        while queue and len(pages) < MAX_PAGES:
            url = queue.pop(0)
            key = urldefrag(url)[0].rstrip("/")
            if key in seen:
                continue
            seen.add(key)
            page = ctx.new_page()
            errs, failed = [], []
            page.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)[:200]))
            page.on("response", lambda r: failed.append((r.url[:120], r.status)) if r.status >= 400 else None)
            page.on("request", lambda rq: apis.setdefault(rq.url.split("#")[0], set()).add(rq.method)
                    if rq.resource_type in ("fetch", "xhr") else None)
            t0 = time.time()
            status, title, links = None, "", []
            try:
                resp = page.goto(url, wait_until="domcontentloaded", timeout=30000)
                status = resp.status if resp else None
                try:
                    page.wait_for_load_state("networkidle", timeout=8000)
                except Exception:
                    pass
                title = page.title()
                links = page.eval_on_selector_all("a[href]", "els=>els.map(e=>e.href)")
                page.screenshot(path=str(R / "evidence" / f"crawl_{len(pages)+1:02d}.png"))
            except Exception as e:
                errs.append(f"NAVIGATION ERROR: {str(e)[:150]}")
            pages.append({"url": url, "status": status, "title": title,
                          "load_s": round(time.time() - t0, 2),
                          "console_errors": errs, "failed_requests": failed[:10]})
            for l in links:
                u = urldefrag(l)[0]
                if urlparse(u).netloc == host and not SKIP.search(u) and u.rstrip("/") not in seen:
                    queue.append(u)
            page.close()
            time.sleep(0.5)  # be gentle with the server
        browser.close()
    (R / "crawl.json").write_text(json.dumps(pages, indent=2))
    (R / "api_inventory.json").write_text(json.dumps({u: sorted(m) for u, m in apis.items()}, indent=2))
    get_urls = sorted(u for u, m in apis.items() if "GET" in m and u.startswith(("http://", "https://")))
    (R / "discovered_apis.json").write_text(json.dumps(get_urls[:40], indent=2))
    print(f"Crawled {len(pages)} pages, found {len(get_urls)} GET API endpoints")


if __name__ == "__main__":
    main()
