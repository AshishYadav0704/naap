"""Render the motion-graphics scenes to 1080p30 H.264, one file per scene.

    python render_scenes.py [scene ...]        (needs: pip install playwright; ffmpeg)

Each frame is drawn deterministically by window.renderScene(name, t), captured
as a JPEG (quality 92) and piped into ffmpeg, so timing is exact.
"""
import os, subprocess, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "scenes")
FPS = 30
CHROME = os.environ.get("CHROME_PATH")
names = sys.argv[1:] or ["hook", "problem", "intro", "slate", "tech", "impact", "outro"]
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, **({"executable_path": CHROME} if CHROME else {}))
    page = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    page.goto("file://" + os.path.join(HERE, "scenes.html"))
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(500)
    for name in names:
        dur = page.evaluate(f"window.SCENES['{name}'].dur")
        frames = int(round(dur * FPS))
        tmp = os.path.join(OUT, f".{name}.tmp.mp4")
        final = os.path.join(OUT, f"{name}.mp4")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                               "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                               "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
        for f in range(frames):
            page.evaluate(f"window.renderScene('{name}', {f / FPS})")
            ff.stdin.write(page.screenshot(type="jpeg", quality=92))
        ff.stdin.close()
        if ff.wait() == 0:
            os.replace(tmp, final)
            print(f"{name}: {frames} frames, {dur}s -> {final}")
        else:
            raise SystemExit(f"ffmpeg failed on {name}")
    b.close()
