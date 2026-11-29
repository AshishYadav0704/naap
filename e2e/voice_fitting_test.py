"""End-to-end voice test in a real browser.

A scripted stand-in for the browser speech recogniser "speaks" Hindi/Hinglish
transcripts into the running app, exactly as Chrome would deliver them, and
the test drives a complete fitting through the real UI and API.

    pip install playwright && playwright install chromium
    NAAP_URL=http://localhost:3000 python e2e/voice_fitting_test.py
"""
import json, os, sys, time
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NAAP_URL", "http://127.0.0.1:3000")
OUT = os.path.join(os.path.dirname(__file__), "screenshots")
stub = open(os.path.join(os.path.dirname(__file__), "speech_stub.js")).read()
os.makedirs(OUT, exist_ok=True)
CHROME = os.environ.get("CHROME_PATH")  # optional: use an installed Chrome
errors = []

def say(page, text, wait=1.2):
    r = page.evaluate("t => window.__say(t)", text)
    assert r == "ok", f"recogniser not listening when saying {text!r}: {r}"
    page.wait_for_timeout(int(wait * 1000))

with sync_playwright() as p:
    browser = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}), headless=True,
                                args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
    ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=1, permissions=["microphone"])
    ctx.add_init_script(stub)
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

    page.goto(f"{BASE}/#/today"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(600)
    page.screenshot(path=f"{OUT}/01_today.png", full_page=True)

    page.get_by_role("button", name="नया नाप लें").first.click(); page.wait_for_timeout(500)
    page.screenshot(path=f"{OUT}/02_measure_empty.png")
    page.get_by_role("button", name="सुनना शुरू करें").click(); page.wait_for_timeout(900)
    state = page.evaluate("() => !!(window.__rec && window.__rec.running)")
    print("listening:", state, "recogniser starts:", page.evaluate("() => window.__recStarts"))

    say(page, "सुनीता जी का ब्लाउज")
    say(page, "लंबाई साढ़े 14")
    say(page, "छाती 36 कमर 23", 1.6)
    page.screenshot(path=f"{OUT}/03_flagged_waist.png")
    say(page, "नहीं 32")
    say(page, "ऊपर की छाती 34 कंधा पौने 15")
    say(page, "बांह लंबाई 10 गोला 12")
    say(page, "आर्महोल सवा 16 गला आगे 7 पीछे 9")
    say(page, "पॉइंट 10")
    say(page, "डिलीवरी 15 तारीख दाम 650 एडवांस 200")
    say(page, "नोट पीछे डोरी और लाइनिंग")
    page.screenshot(path=f"{OUT}/04_full_fitting.png", full_page=True)
    say(page, "सेव करो", 1.5)
    page.screenshot(path=f"{OUT}/05_save_confirm.png")
    say(page, "हाँ", 2.5)
    page.wait_for_url("**/#/order/*", timeout=8000)
    page.wait_for_timeout(800)
    page.screenshot(path=f"{OUT}/06_order_slip.png", full_page=True)
    print("order url:", page.url)
    print("spoken replies:", json.dumps(page.evaluate("() => window.__spoken"), ensure_ascii=False, indent=0))
    slip_text = page.inner_text("article")
    print("SLIP:\n", slip_text[:900])
    for expected in ("सुनीता शर्मा", "14½", "14¾", "16¼", "₹650", "₹450", "15 दिसंबर"):
        assert expected in slip_text, f"order slip is missing {expected!r}"
    assert "कमर Waist\n32" in slip_text, "the corrected waist (32) should be on the slip"

    # customer history
    page.goto(f"{BASE}/#/customers"); page.wait_for_timeout(800)
    page.get_by_text("सुनीता शर्मा").first.click(); page.wait_for_timeout(900)
    page.screenshot(path=f"{OUT}/07_customer_history.png", full_page=True)

    # mobile
    m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, permissions=["microphone"], is_mobile=True, has_touch=True)
    m.add_init_script(stub)
    mp = m.new_page()
    mp.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
    mp.goto(f"{BASE}/#/today"); mp.wait_for_load_state("networkidle"); mp.wait_for_timeout(500)
    mp.screenshot(path=f"{OUT}/08_mobile_today.png")
    mp.goto(f"{BASE}/#/measure"); mp.wait_for_timeout(700)
    mp.get_by_role("button", name="सुनना शुरू करें").click(); mp.wait_for_timeout(800)
    say(mp, "प्रिया जी की कुर्ती")
    say(mp, "लंबाई 40 छाती साढ़े 35")
    mp.screenshot(path=f"{OUT}/09_mobile_measure.png")
    browser.close()

print("\nCONSOLE/PAGE ERRORS:", json.dumps(errors, ensure_ascii=False, indent=1) if errors else "none")
assert not errors, "the page logged errors"
print("PASS: full spoken fitting -> order")
