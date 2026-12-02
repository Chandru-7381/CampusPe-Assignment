from config import BASE_URL
from helpers import settle


def test_home_timing(page):
    """TC-PERF-01 | Home page load timing | TTFB < 1.5s and load event < 5s | non-functional"""
    page.goto(BASE_URL, wait_until="load")
    t = page.evaluate("()=>{const n=performance.getEntriesByType('navigation')[0];return {ttfb:n.responseStart,load:n.loadEventEnd}}")
    assert t["ttfb"] < 1500, f"TTFB {t['ttfb']:.0f}ms"
    assert t["load"] < 5000, f"Load {t['load']:.0f}ms"


def test_page_weight_and_request_count(page):
    """TC-PERF-02 | Page weight and request count | < 5 MB transferred and < 100 requests | non-functional"""
    page.goto(BASE_URL, wait_until="load")
    settle(page)
    r = page.evaluate("()=>{const e=performance.getEntriesByType('resource');return {n:e.length,b:e.reduce((s,x)=>s+(x.transferSize||0),0)}}")
    assert r["b"] < 5 * 1024 * 1024, f"{r['b']/1048576:.1f} MB transferred"
    assert r["n"] < 100, f"{r['n']} requests"


def test_no_failed_resources(page):
    """TC-PERF-03 | No failed resource requests on home | No 4xx/5xx sub-resources | non-functional"""
    bad = []
    page.on("response", lambda r: bad.append((r.url[:90], r.status)) if r.status >= 400 else None)
    page.goto(BASE_URL, wait_until="load")
    settle(page)
    assert not bad, f"Failed resources: {bad[:5]}"
