"""End-to-end voice test in a real browser.

A scripted stand-in for the browser speech recogniser "speaks" Hindi/Hinglish
transcripts into the running app, exactly as Chrome would deliver them, and
the test drives a complete fitting through the real UI and API.

    pip install playwright && playwright install chromium
    NAAP_URL=http://localhost:3000 python e2e/voice_edges_test.py
"""
import json, os, time
from playwright.sync_api import sync_playwright
BASE = os.environ.get("NAAP_URL", "http://127.0.0.1:3000")
OUT = os.path.join(os.path.dirname(__file__), "screenshots")
stub = open(os.path.join(os.path.dirname(__file__), "speech_stub.js")).read()
os.makedirs(OUT, exist_ok=True)
CHROME = os.environ.get("CHROME_PATH")  # optional: use an installed Chrome
errors = []
def say(page, text, wait=1.1):
    assert page.evaluate("t => window.__say(t)", text) == "ok", text
    page.wait_for_timeout(int(wait * 1000))
def values(page):
    return page.evaluate("""() => [...document.querySelectorAll('#register-title ~ ol li, section[aria-labelledby=register-title] ol li')].map(li => li.innerText.replace(/\\s+/g,' ').trim())""")
with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}), headless=True, args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
    ctx = b.new_context(viewport={"width": 1366, "height": 900}, permissions=["microphone"])
    ctx.add_init_script(stub)
    ctx.add_init_script("localStorage.setItem('naap.settings.v1', JSON.stringify({lang:'en', readBack:true, chime:true, shopName:'Rekha Tailors'}))")
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(f"{BASE}/#/measure"); pg.wait_for_timeout(700)
    pg.get_by_role("button", name="Start listening").click(); pg.wait_for_timeout(700)
    say(pg, "new customer Neha Kapoor phone 98100 12345 kurti")
    say(pg, "length forty two chest thirty six")
    say(pg, "waist 290", 1.4)
    print("after 290:", [v for v in values(pg) if v.lower().startswith('3 ') or 'waist' in v.lower()][:1])
    say(pg, "no")                       # reject the flagged value -> cleared, asked again
    print("after no:", [v for v in values(pg) if 'Waist' in v][:1])
    say(pg, "29")                        # bare number goes to the field on screen (waist)
    say(pg, "hip forty")
    say(pg, "undo")                      # removes hip
    say(pg, "skip")                      # skip the next field (hip) -> shoulder next
    say(pg, "15")
    say(pg, "read back", 1.4)
    print("spoken:", json.dumps(pg.evaluate("() => window.__spoken.slice(-3)"), ensure_ascii=False))
    pg.get_by_role("button", name="Edit Sleeve length").click(); pg.wait_for_timeout(300)
    for k in ["1", "8", "½"]: pg.get_by_role("button", name=k, exact=True).click()
    pg.get_by_role("button", name="Save value").click(); pg.wait_for_timeout(400)
    rows = values(pg)
    for r in rows[:7]: print("  ", r)
    pg.screenshot(path=f"{OUT}/10_english_mode.png", full_page=True)
    say(pg, "delivery next saturday price 900 advance 1000")   # advance > price must block save
    say(pg, "save", 1.2)
    blocked = pg.get_by_text("Advance is more than the price").count() > 0
    print("save blocked:", blocked)
    assert blocked, "saving must be blocked when advance > price"
    pg.screenshot(path=f"{OUT}/11_save_blocked.png")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

    # voice question on Today
    pg.goto(f"{BASE}/#/today"); pg.wait_for_timeout(800)
    pg.get_by_role("button", name="Ask", exact=True).click(); pg.wait_for_timeout(600)
    say(pg, "which orders are late", 1.5)
    print("ask answer:", pg.locator("[aria-live=polite]").first.inner_text())

    # browser with no speech recognition at all (e.g. Firefox)
    c2 = b.new_context(viewport={"width": 1366, "height": 900})
    c2.add_init_script("delete window.SpeechRecognition; delete window.webkitSpeechRecognition;")
    p2 = c2.new_page(); p2.goto(f"{BASE}/#/measure"); p2.wait_for_timeout(700)
    p2.get_by_role("button", name="सुनना शुरू करें").click(); p2.wait_for_timeout(500)
    print("no-speech browser msg:", p2.get_by_role("alert").first.inner_text())
    p2.fill("#typed", "kamar saadhe battees"); p2.keyboard.press("Enter"); p2.wait_for_timeout(900)
    print("typed fallback row:", [r for r in values(p2) if 'कमर' in r][:1])
    b.close()
print("ERRORS:", errors or "none")
assert not errors, "the page logged errors"
print("PASS: edge paths")
