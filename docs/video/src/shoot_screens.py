"""2x screenshots of real app screens for the product-intro shot (no simulated input)."""
import os
from playwright.sync_api import sync_playwright
BASE = os.environ.get("NAAP_URL", "http://127.0.0.1:3000")
CHROME = os.environ.get("CHROME_PATH")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
shots = [("today", "/#/today", 0), ("measure", "/#/measure?customer=1", 0), ("history", "/#/customers/1", 0), ("slip", "/#/order/1", 0)]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, **({"executable_path": CHROME} if CHROME else {}))
    page = b.new_page(viewport={"width": 1200, "height": 1040}, device_scale_factor=2)
    for name, path, scroll in shots:
        page.goto(BASE + path); page.wait_for_load_state("networkidle"); page.wait_for_timeout(900)
        if scroll: page.mouse.wheel(0, scroll); page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, f"{name}.jpg"), type="jpeg", quality=92)
    b.close()
print("ok")
