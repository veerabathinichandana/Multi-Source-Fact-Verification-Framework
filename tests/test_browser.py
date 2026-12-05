"""End-to-end browser test (Playwright + Chromium) against the real Streamlit server with mocked network.
Needs: pip install playwright && playwright install chromium   (optional; not required to run the app)."""
import os, subprocess, sys, time, socket, signal
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAIL = 0
def ok(n, c, x=""):
    global FAIL; print(("PASS " if c else "FAIL ") + n + (" - " + x if x else "")); FAIL += (not c)
def serve(port, **env):
    p = subprocess.Popen([sys.executable, "-m", "streamlit", "run", os.path.join(ROOT, "tests", "mock_server.py"), "--server.headless", "true",
                          "--server.port", str(port), "--browser.gatherUsageStats", "false"], cwd=ROOT, env=dict(os.environ, **env), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try: socket.create_connection(("localhost", port), 1).close(); break
        except OSError: time.sleep(0.5)
    return p
nav = lambda pg, name: pg.locator(f"[class*=st-key-nav_{name}] button").click()
def verify(pg, text="Drinking hot water cures COVID-19"):
    pg.get_by_role("textbox").first.fill(text); pg.keyboard.press("Control+Enter"); pg.wait_for_timeout(300)
    pg.locator(".st-key-verify_btn button").click(); pg.wait_for_selector(".vcard", timeout=40000); pg.wait_for_timeout(500)

srv = serve(8611, MOCK_HOSTILE="0")
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(permissions=["clipboard-read", "clipboard-write"], accept_downloads=True, viewport={"width": 1400, "height": 1000})
        pg = ctx.new_page(); errors = []; pg.on("pageerror", lambda e: errors.append(str(e))); pg.goto("http://localhost:8611")
        pg.wait_for_selector("text=Verify claims with")
        ok("Home page renders hero, workflow and local illustration", pg.locator(".hero-img").count() == 1 and pg.locator(".flow .step").count() == 5 and pg.evaluate("document.querySelector('.hero-img').naturalWidth") > 0)
        ok("no broken images on Home", pg.evaluate("[...document.images].every(i => i.complete && i.naturalWidth > 0)"))
        pg.locator(".st-key-hero_cta button").click(); pg.wait_for_selector("text=Input type")
        ok("hero button opens Verify Claims", True)
        pg.locator(".st-key-verify_btn button").click(); pg.wait_for_selector("text=Please enter a claim"); ok("empty input rejected in browser", True)
        verify(pg); ok("verdict card + 4 evidence cards rendered", pg.locator(".vcard").count() == 1 and pg.locator(".ev").count() == 4 and "92%" in pg.locator(".vcard").inner_text())
        pg.frame_locator("iframe").first.get_by_role("button").click(); pg.wait_for_timeout(600)
        clip = pg.evaluate("navigator.clipboard.readText()")
        ok("clipboard really contains verdict + explanation", "Verdict: False" in clip and "Evidence [1] and [2]" in clip, repr(clip[:80]))
        with pg.expect_download() as d: pg.get_by_role("button", name="Download report").click()
        txt = open(d.value.path(), encoding="utf-8").read()
        ok("downloaded report has real results", "VERIFICATION REPORT" in txt and "Verdict    : False" in txt and "https://www.politifact.com/x" in txt and "Confidence : 92%" in txt)
        pg.locator('label:has(input[type=radio])').filter(has_text="Fact-check").first.click(); pg.wait_for_timeout(1500)
        ok("filter Fact-check -> 1 fact-check card", pg.locator(".ev").count() == 1 and "FACT-CHECK" in pg.locator(".ev").first.inner_text())
        pg.locator('label:has(input[type=radio])').filter(has_text="All sources").first.click(); pg.wait_for_timeout(1000)
        ok("All sources restores 4 cards", pg.locator(".ev").count() == 4)
        pg.get_by_placeholder("Filter by publisher or title").fill("bbc"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1200)
        ok("search 'bbc' -> 1 card", pg.locator(".ev").count() == 1)
        # dashboard reflects the real run
        nav(pg, "Dashboard"); pg.wait_for_selector(".kpi"); k = pg.locator(".kpi").all_inner_texts()
        kk = [x.lower().split() for x in k]
        ok("Dashboard shows 1 verified claim, False = 1, True = 0", kk[0][3] == "1" and kk[2][0] == "false" and kk[2][1] == "1" and kk[1][1] == "0", str(k[:3]))
        ok("Dashboard donut + recent activity visible", pg.locator(".donut-wrap svg").count() == 1 and pg.locator(".act").count() == 1)
        # history
        nav(pg, "History"); pg.wait_for_selector("text=Export CSV")
        ok("History lists the verification with verdict pill", pg.locator("text=Drinking hot water cures COVID-19").count() >= 1 and pg.locator(".vpill").count() >= 1)
        pg.locator(".st-key-hist_search input").fill("zzz-no-match"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1000)
        ok("history search with no match shows message", pg.locator("text=No history entries match").count() == 1)
        pg.locator(".st-key-hist_search input").fill(""); pg.keyboard.press("Enter"); pg.wait_for_timeout(1000)
        pg.locator("[class*=st-key-view_] button").first.click(); pg.wait_for_selector(".vcard"); ok("'View result' reopens the saved result", True)
        nav(pg, "Verify\\ Claims") if False else pg.locator("[class*=st-key-nav_Verify] button").click()
        pg.get_by_role("button", name="Clear result").click(); pg.wait_for_timeout(1000)
        ok("Clear removes result and input", pg.locator(".vcard").count() == 0 and pg.get_by_role("textbox").first.input_value() == "")
        nav(pg, "History"); pg.wait_for_selector("text=Export CSV"); ok("history survives Clear", pg.locator("[class*=st-key-view_]").count() == 1)
        pg.locator(".st-key-hist_clear button").click(); pg.wait_for_selector("text=Delete all 1 history entries"); pg.locator(".st-key-hist_confirm button").click(); pg.wait_for_selector("text=No claims verified yet")
        ok("Clear history needs confirmation, then empties history", True)
        nav(pg, "Dashboard"); pg.wait_for_selector("text=No verification data yet"); ok("Dashboard back to empty state after Clear history", True)
        nav(pg, "About"); pg.wait_for_selector("text=Methodology"); ok("About page renders", pg.locator(".arch .layer").count() == 3)
        ok("no JavaScript errors across all pages", not errors, str(errors[:2]))
        # responsive checks (fresh page at phone width)
        m = ctx.new_page(); m.set_viewport_size({"width": 390, "height": 844}); m.goto("http://localhost:8611"); m.wait_for_selector("text=Verify claims with"); m.wait_for_timeout(800)
        ok("mobile width: Home has no horizontal overflow", m.evaluate("document.querySelector('[data-testid=stMain]').scrollWidth <= window.innerWidth + 2"))
        ok("mobile width: workflow stacks vertically", m.evaluate("(() => { const s=[...document.querySelectorAll('.flow .step')]; return s[1].getBoundingClientRect().top > s[0].getBoundingClientRect().top + 20; })()"))
        b.close()
finally:
    srv.send_signal(signal.SIGTERM); srv.wait(10)

srv = serve(8612, MOCK_HOSTILE="1")
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); dialogs = []; pg.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
        pg.goto("http://localhost:8612"); pg.wait_for_selector("text=Verify claims with"); pg.locator(".st-key-hero_cta button").click(); pg.wait_for_selector("text=Input type"); verify(pg); pg.wait_for_timeout(800)
        html = pg.content()
        ok("hostile evidence (<img onerror>, <b>, javascript: URL) is rendered inert", pg.locator(".ev img.bad, .ev-title img").count() == 0 and not dialogs and 'href="javascript' not in html and "&lt;img" in html, str(dialogs))
        b.close()
finally:
    srv.send_signal(signal.SIGTERM); srv.wait(10)
print("\nFAILURES:", FAIL); sys.exit(1 if FAIL else 0)
