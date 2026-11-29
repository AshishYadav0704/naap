# Round 2 submission checklist (deadline: 30 Nov, 11:59 PM)

Submit is final. After you click Submit, the links and the deck are checked within about a minute. If something fails (for example the repo is private, or the video is private or too long), the submission goes back to draft and you get an email.

## 1. Code on GitHub (public)
```bash
cd naap                                   # this folder
git remote add origin https://github.com/<your-username>/naap.git
git push -u origin main
```
- [ ] Create the empty repo on GitHub first (**New repository → naap → Public**, with no README).
- [ ] Open the repo page in a private window and confirm it is visible without signing in.
- [ ] `.env` is not committed (it is in `.gitignore`). `.env.example` lists every variable, all blank.

## 2. Prove `docker compose up` from a fresh copy (5 minutes; this is the gate)
```bash
cd /tmp && git clone https://github.com/<your-username>/naap.git naap-check && cd naap-check
docker compose up --build
```
- [ ] The build finishes and the log shows `Naap 0.9.0 ready on port 3000`.
- [ ] http://localhost:3000 shows the Today board with demo orders.
- [ ] In Chrome, **नया नाप लें**, then the mic, then "लंबाई साढ़े चौदह" writes 14½.
- [ ] `docker compose ps` shows the container as `healthy`.
- [ ] Clean up with `docker compose down -v`.

## 3. Demo video on YouTube (public or unlisted, 3:00 or less)
- [ ] Record the live demo and narration per `docs/video/RECORDING_GUIDE.md`.
- [ ] `./assemble.sh --demo … --voice …` prints a total under 3:00.
- [ ] Upload with the title and description from `docs/video/YOUTUBE.md`, the thumbnail `docs/video/naap_thumbnail.jpg`, and the subtitles `naap_demo_final.srt`.
- [ ] Visibility is **Public** or **Unlisted**, not Private. Test the link in a private window.
- [ ] Paste the YouTube link into the README's quick-start section (optional but nice).

## 4. Pitch deck (PDF)
- [ ] `docs/Naap_Pitch_Deck.pdf`: 14 pages, about 0.3 MB (limit: 30 pages, 10 MB). All text is selectable.
- [ ] It covers problem and solution, users and market size, dependencies with cost and failure plans, and go-to-market, as asked.

## 5. Live link (optional, small bonus)
The microphone only works on HTTPS or localhost. A free HTTPS host that builds the Dockerfile works, for example a Render web service:
**New → Web Service → your repo → Runtime: Docker → port 3000.** Data on free tiers resets on restart, and the demo shop is re-seeded each time.
- [ ] Open the URL in Chrome and check the mic prompt appears and "लंबाई साढ़े चौदह" works.

## 6. Final read-through
- [ ] The deck, README and video say the same things. Planned items (more languages, offline speech, Plus pricing) are labelled as planned everywhere.
- [ ] Submit on the hackathon portal: GitHub URL, YouTube URL, deck PDF, and the optional live URL.
