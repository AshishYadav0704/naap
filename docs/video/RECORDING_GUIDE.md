# Recording and editing guide (about 45 minutes)

**Toolchain:** everything is free. The motion graphics are already rendered, from HTML/CSS through headless Chrome into ffmpeg. You record with macOS's built-in screen recorder (or OBS) and the built-in mic. `assemble.sh` does the edit, the audio clean-up, the loudness and the export with ffmpeg. DaVinci Resolve is optional, if you want to fine-tune by hand (`naap_timeline.edl` imports into it).

## 1. Prepare the app (5 min)
1. Run `docker compose down -v && docker compose up` in the repo, so you start from the demo shop.
2. Open **Chrome** at `http://localhost:3000`. Use a fresh profile or a guest window (no extensions, no bookmarks bar: ⌘⇧B).
3. Set the window to exactly 1920×1080 if your display allows; otherwise use full screen (⌃⌘F). Set Chrome zoom to 110% so text reads well on YouTube.
4. Allow the microphone once (click the mic, then **Allow**). Confirm that the language button shows "English", which means the UI is currently in **हिंदी**.
5. Turn the Mac's volume to about 60% so the app's spoken replies are audible in the recording. Close Slack, mail and anything else that might pop a notification. Turn on Do Not Disturb.

## 2. Record the live demo (15 min, 2–3 takes)
**Simplest:** press ⌘⇧5, choose **Record Selected Portion** (or the entire screen), then **Options → Microphone: MacBook Air Microphone** and **Show Mouse Clicks**. That records your voice and the app's replies through the speakers.

**Cleaner audio (optional):** use OBS Studio with **macOS Screen Capture** (captures app audio directly) plus **Audio Input Capture** for your mic, recording at 1920×1080, 30 fps, MP4.

Follow the table in `SCRIPT.md` (0:45–2:05). Tips:
- Speak at your normal pace, and pause until the chime before the next phrase.
- Move the cursor only when you click. Keep your hands off the trackpad while dictating; that is the point of the product.
- Aim for 70–90 seconds. Keep the best take and trim the start and end in QuickTime (⌘T) if needed.
- If Chrome mishears something, correct it by voice. Real corrections are convincing.

## 3. First assembly (2 min)
```bash
cd docs/video
./assemble.sh --demo ~/Desktop/naap-demo.mov          # needs: brew install ffmpeg
```
This writes `naap_demo_final.mp4` and `naap_demo_final.srt`. The captions shift automatically to your demo's length. Watch it once.

## 4. Record the narration (15 min)
1. Play `naap_demo_final.mp4` on the laptop with headphones on, and record your voice with QuickTime (**File → New Audio Recording**) or Audacity, reading `SCRIPT.md` in sync with the picture. One continuous take for the whole video is easiest. Re-record any line you stumble on.
2. Record in a quiet room with soft furnishings, about 20 cm from the mic. Export as `narration.m4a` or `.wav`.
3. You don't need to clean it up by hand. `assemble.sh` applies a high-pass filter, noise reduction, gentle compression and loudness normalisation (−14 LUFS).

## 5. Final assembly (2 min)
```bash
./assemble.sh --demo ~/Desktop/naap-demo.mov --voice ~/Desktop/narration.m4a
# optional: --burn-captions to draw the subtitles into the picture, --no-music to drop the music bed
```
Check that the total printed is under **3:00**, then watch the final file from start to finish.

## 6. Upload
1. Go to YouTube, then **Create → Upload**, and choose `naap_demo_final.mp4`. Set visibility to **Unlisted** or **Public** (both are accepted).
2. Copy the title and description from `YOUTUBE.md`. Upload `naap_thumbnail.jpg` as the custom thumbnail (your channel may need phone verification first).
3. Under **Subtitles**, add English and upload `naap_demo_final.srt` (with timing).
4. Open the link in a private window to confirm that it plays without signing in.

## Audio checklist
- Narration is always louder than the music. `assemble.sh` ducks the music by about 18 dB whenever anyone speaks.
- The app's spoken replies ("कमर तेईस? पिछली बार बत्तीस था…") must be audible, because they show the voice loop working.
- The music bed (`music/naap_ambient_bed.m4a`) was generated for this project by `src/make_music.py`, so there are no licensing issues. If you prefer a track from the YouTube Audio Library, pass it with `--no-music` removed and the file swapped in `assemble.sh` (`MUSIC=`).

## Rebuilding the motion graphics (only if you change them)
```bash
cd docs/video/src
pip install playwright numpy && playwright install chromium
python shoot_screens.py      # real app screens for the intro shot (app must be running)
python render_scenes.py      # all scenes -> ../scenes/*.mp4
python make_music.py         # the ambient bed
```
