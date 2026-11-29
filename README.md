# Naap · नाप

**A hands-free measurement book for India's neighbourhood tailors.** The tailor keeps both hands on the tape and says the numbers the way she always has ("lambai saadhe chaudah, chhati chhattees, kandha paune pandrah"). Naap writes each one into the right field, reads it back, catches the expensive mistakes, and turns the fitting into an order with a delivery date.

Built for the Scaler × Wispr Flow hackathon, theme **Livelihoods and small business**.

![Measuring screen: the waist value 23 is flagged in red because last time it was 32](docs/screenshots/measure-check.png)

## Quick start

```bash
git clone <this repo> naap && cd naap
docker compose up
```

Open **http://localhost:3000** in **Chrome or Edge** and allow the microphone. (Safari 14.1+ also has speech recognition, but we tested with Chrome.) No `.env` file and no API key is needed. The app starts with a small demo shop (8 customers, 8 orders) so every screen has real data.

Then tap **नया नाप लें / Start a fitting**, tap the mic once, and speak:

| Say (Hindi or Hinglish) | What happens |
|---|---|
| "सुनीता जी का ब्लाउज" / "Sunita ji ka blouse" | Finds the saved customer Sunita Sharma (in either script) and loads her last blouse fitting |
| "लंबाई साढ़े चौदह" / "lambai saadhe chaudah" | Length = 14½, and the tape slides to 14½ |
| "छाती छत्तीस, कमर तेईस" | Chest 36. Waist 23 is flagged: *"कमर तेईस? पिछली बार बत्तीस था। सही है?"* |
| "नहीं, बत्तीस" / "nahi, 32" | Corrects the waist to 32 |
| "कंधा पौने पंद्रह, बांह लंबाई दस गोला बारह" | Shoulder 14¾, sleeve length 10, sleeve round 12 |
| "गला आगे सात पीछे नौ" | Front neck 7, back neck 9 |
| "डिलीवरी पंद्रह तारीख, दाम साढ़े छह सौ, दो सौ एडवांस" | Delivery on the 15th, price ₹650, advance ₹200 |
| "नोट: पीछे डोरी और लाइनिंग" | Adds a style note, kept word for word |
| "पढ़ के सुनाओ" | Reads every measurement back, then lists the ones still missing |
| "सेव करो" … "हाँ" | Asks for confirmation, then saves the order and opens the slip with a WhatsApp message for the customer |

You can also switch to English (top bar) and say "waist thirty two and a half", or type any of these into the **type instead** box.

To reset the demo data, run `docker compose down -v`.

## The problem

India has nearly **11 million custom tailors**. About **71% are women**, **eight in ten are self-employed**, and the median self-employed tailor earns about **₹6,000 a month** ([Data For India, from PLFS Jan–Dec 2025](https://www.dataforindia.com/custom-tailoring/)).

A saree blouse alone needs eight or more measurements, spoken the Indian way: *saadhe chaudah* (14½), *paune pandrah* (14¾). Both hands are on the tape, so the numbers get scribbled into a paper register between measurements or written later from memory. That leads to three costly failures:

- One wrong number means a remake or spoiled fabric.
- A lost page means re-measuring a regular customer.
- Delivery dates live in the same notebook, so deadlines get missed and customers make repeat trips.

Existing tailor apps (Tailo360, NoolTech, ezyTailor, Darzee and others) are typed forms, which make the tailor put the tape down after every number. The problem peaks before festivals and weddings, when orders pile up and mistakes cost the most.

## Why voice, and what makes Naap different

- **One tap per fitting, not per number.** Listening stays on through the whole fitting: it restarts itself, mutes while the app is speaking so it never hears itself, and pauses after 2½ minutes of silence. The tailor can also say "ruko" to pause.
- **It speaks tailor.** Numbers can come as Hindi words (1–99), digits or English, with Indian fractions (*saadhe, sawa, paune, dedh, dhai, aadha, aur aadha, point paanch*). Field names work in Devanagari or Latin script, including shop vocabulary such as *teera, mohri, chaak, gala aage/peeche* and *baanh lambai/gola*. A bare number goes to whichever field is next on the checklist, just as a tailor dictates in order.
- **Guard-rails at the moment of measuring.** Values outside the usual range are flagged, with a guess at what was meant ("chhati 360" leads to *"did you mean 36?"*). Each value is also compared with this customer's last fitting, and big changes are read out for a yes/no. The tailor answers "haan", "nahi" or the corrected number without touching the screen.
- **Numbers never come from an AI guess.** A deterministic parser produces every measurement and records the exact words it came from (`evidence`). An optional LLM only helps with free-form notes and with field names the parser does not know. A number it suggests is accepted only if our own number reader finds that number in the transcript (see [the guard-rail test](backend/tests/test_providers.py)).
- **The register becomes a business.** Each fitting becomes an order with a delivery date and status. The **Today** board shows late, due-today and upcoming orders. You can ask by voice: *"aaj kiski delivery hai?"*, *"kaun se order late hain?"*, *"Sunita ka naap"*. One tap sends a WhatsApp message when an order is ready.

## What is implemented

**Hands-free fitting** (`frontend/src/screens/Measure.tsx`, `backend/app/nlu/`)
- Continuous listening with the browser's speech recognition in Chrome or Edge (`hi-IN` or `en-IN`), plus a live waveform and live partial transcript.
- Optional server speech-to-text (Sarvam `saaras:v3`, or an OpenAI-compatible API). In-browser voice-activity detection cuts speech into 16 kHz WAV phrases before upload.
- Five garment checklists with plausible adult ranges in inches:
  - saree blouse (11 measurements)
  - kurti/kurta (11)
  - salwar/churidar (6)
  - pant (6)
  - shirt (8)
- A tape reader that slides to each spoken value, a "heard → written" log, and a numeric keypad (¼ ½ ¾) for manual fixes.
- Voice commands: correction ("nahi 34"), undo ("pichla hatao"), read-back ("padh ke sunao"), skip ("agla"), pause ("ruko") and save with confirmation ("save karo" … "haan").
- Customers identified by voice ("Priya ji ka blouse", "nayi customer Sunita Devi, phone 98765 43210"). Names match across scripts, and the app offers "Did you mean…?" choices when unsure.
- Order details by voice:
  - Delivery: *aaj, kal, parson, 5 din mein, agle hafte, agle shanivaar, 15 tareekh, 20 December*.
  - Price and advance: *daam saadhe chhah sau*, *200 advance*.
  - Style notes.
- Spoken replies say numbers the Indian way (*साढ़े चौदह*), through the browser's voice or Sarvam's Bulbul voice, plus a soft chime per number.

**Records**
- Validated order creation: known fields only, values 0–200 in, advance ≤ price, 10-digit phone.
- Measurements are versioned and never overwritten. "Reuse last measurements" serves regular customers.
- Each saved measurement set stores the words that were heard, so any number can be traced.
- A status pipeline (measured → cutting → stitching → ready → delivered), a Today board, a printable order slip and WhatsApp links with a Hindi message.
- Customer search by voice or text, in either script.

**Product quality**
- Bilingual Hindi/English UI, responsive down to 360 px with a fixed voice dock on phones, keyboard focus states and reduced-motion support.
- A settings sheet that shows exactly which speech, understanding and voice providers are active, and where each one runs.

## Architecture

```mermaid
flowchart LR
  subgraph Browser
    MIC[Microphone] --> SR[Browser speech recognition<br/>hi-IN / en-IN, continuous]
    MIC --> VAD[Voice-activity detector<br/>16 kHz WAV phrases]
    UI[React app<br/>fitting state + checks] --> TTS[Speech synthesis<br/>+ chime]
  end
  subgraph "Naap server (FastAPI, one container)"
    STT[/api/stt/]
    PARSE[/api/parse/<br/>Hinglish measurement engine/]
    ASSIST[LLM assist<br/>evidence-verified]
    REC[(SQLite<br/>customers · measurement sets · orders)]
    TTSAPI[/api/tts/]
  end
  SR -- transcript --> PARSE
  VAD -- audio --> STT -- transcript --> PARSE
  PARSE -- customer match, last fitting --> REC
  PARSE -. optional .-> ASSIST
  PARSE -- actions + reply --> UI
  UI -- save order --> REC
  UI -. optional .-> TTSAPI
  STT -. key set .-> SARVAM1[(Sarvam STT /<br/>OpenAI-compatible)]
  ASSIST -. key set .-> LLM[(Gemini / Sarvam /<br/>OpenAI-compatible)]
  TTSAPI -. key set .-> SARVAM2[(Sarvam Bulbul)]
```

1. **Capture.** By default the browser recognises speech, which needs no key. With `SARVAM_API_KEY` (or `OPENAI_API_KEY`) the browser instead sends short phrases to `/api/stt`.
2. **Understand.** `POST /api/parse` runs the rule engine (`backend/app/nlu/parser.py`) with the screen's context: garment, values so far, the field it expects next, anything awaiting confirmation, and the customer. It returns typed actions such as `set_measurement`, `set_customer`, `set_delivery`, `undo` and `confirm`, each with the words it came from, any warnings, and a spoken reply. **It never saves anything.**
3. **Check.** Range and history checks run on the server against the customer's last fitting for that garment. The browser repeats the same checks for keypad entries.
4. **Confirm and save.** Only "haan" or the save button calls `POST /api/orders`, which validates the order and stores a new measurement set, the transcript and the order.

The providers sit behind one registry (`backend/app/providers/registry.py`). Swapping a vendor means changing one adapter and one environment variable. Every call is timed, and failures are recorded and shown in Settings; when a provider fails, the app falls back to the browser or the rule engine.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Web app | React 19, TypeScript, Vite, Tailwind CSS 4, Mukta + Rozha One fonts (bundled) | Fast, typed, works offline after load. Fonts are served locally, so no CDN is needed |
| Voice in the browser | Web Speech API, Web Audio (waveform, VAD), MediaDevices | Zero-cost, zero-key speech for Hindi and English |
| API | Python 3.13, FastAPI, Pydantic 2, httpx | Validation at the edge, async provider calls |
| Storage | SQLite (WAL) on a Docker volume | One file, no extra service, versioned measurement sets |
| Optional AI | Sarvam (`saaras:v3`, `bulbul:v3`, `sarvam-30b`), Gemini (`gemini-3.5-flash-lite`), any OpenAI-compatible API | Indian-language speech and voices, free-tier LLM |
| Packaging | One multi-stage Dockerfile, Docker Compose, healthcheck, non-root user | `docker compose up` and nothing else |

## Project structure

```
.
├── docker-compose.yml        # one service on port 3000, named volume for data
├── Dockerfile                # stage 1 builds the web app, stage 2 serves it with the API
├── .env.example              # every optional setting, all blank by default
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app, security headers, serves the built web app
│   │   ├── config.py         # settings from env, safe defaults
│   │   ├── nlu/              # the Hinglish measurement engine
│   │   │   ├── lexicon.py    # numbers 0-99, fractions, fields, garments, commands (both scripts)
│   │   │   ├── numbers.py    # saadhe/paune/sawa, sau/hazaar, English, phone digits
│   │   │   ├── parser.py     # utterance -> actions, checks, spoken reply
│   │   │   ├── dates.py      # kal, parson, 15 tareekh, agle shanivaar...
│   │   │   └── translit.py   # Devanagari <-> Latin, phonetic keys, name matching
│   │   ├── assist.py         # optional LLM help, evidence-verified
│   │   ├── ask.py            # spoken questions on the Today screen
│   │   ├── providers/        # Sarvam / Gemini / OpenAI-compatible adapters
│   │   ├── routers/          # voice, records, system endpoints
│   │   ├── db.py, seed.py, schemas.py
│   └── tests/                # 78 tests: parser, API, providers (mocked HTTP)
├── frontend/src/
│   ├── voice/                # useVoice (continuous recognition, VAD), speaker, WAV encoder
│   ├── fitting/model.ts      # fitting state: applying actions, checks, building the order
│   ├── screens/              # Today, Measure, Customers, OrderSlip
│   └── components/           # TapeReader, mic + waveform, keypad, UI kit
├── e2e/                      # browser tests that "speak" into the real app
└── docs/                     # pitch deck, demo-video kit, screenshots
```

## Configuration

Everything is optional. Copy `.env.example` to `.env` and fill in only what you want to try, then run `docker compose up` again.

| Variable | Default | What it does |
|---|---|---|
| `SARVAM_API_KEY` | empty | Turns on Sarvam speech-to-text (Indian accents, code-mixed speech), Sarvam's Bulbul voice, and Sarvam as the LLM if no other key is set |
| `SARVAM_STT_MODEL` / `SARVAM_TTS_MODEL` / `SARVAM_TTS_SPEAKER` / `SARVAM_LLM_MODEL` | `saaras:v3` / `bulbul:v3` / `shubh` / `sarvam-30b` | Sarvam model choices |
| `GEMINI_API_KEY` | empty | Turns on Gemini to tidy style notes into tags, and to name a field the parser did not recognise |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `OPENAI_STT_MODEL` | empty, OpenAI, `gpt-6-luna`, `gpt-4o-mini-transcribe` | Any OpenAI-compatible endpoint (OpenAI, Groq, OpenRouter, a local Ollama) |
| `STT_PROVIDER` / `LLM_PROVIDER` / `TTS_PROVIDER` | `auto` | Force a provider (`browser`, `rules`, `sarvam`, `gemini`, `openai`); `auto` picks the first one with a key |
| `PROVIDER_TIMEOUT_SECONDS` | `20` | Timeout for every external call |
| `SEED_DEMO_DATA` | `true` | Load the demo shop on first start |

**Demo mode is simply the default.** With no keys, speech recognition runs in the browser, understanding runs in the built-in rule engine on the server, and replies use the browser's voice. Settings → *What powers the voice* says this plainly, and the server log prints it at startup. Nothing is simulated: every number on screen came from words that were actually spoken (or typed) and parsed.

API keys stay on the server and are never sent to the browser.

## Running without Docker (development)

```bash
# API (Python 3.11+)
cd backend && python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
DATA_DIR=./data uvicorn app.main:app --reload --port 3000

# Web app with hot reload (Node 20.19+ or 22+), in another terminal
cd frontend && npm ci && npm run dev     # http://localhost:5173, proxies /api to :3000
```

## Tests

```bash
cd backend && pytest                    # 78 tests: numbers, fields, corrections, dates, API, providers
```

The browser tests replace the browser's speech recogniser with a scripted stand-in that "speaks" Hindi transcripts into the real app. One test drives a complete fitting, from customer and eleven measurements, through a flagged value and its correction, to delivery, price, a note, "save" and "haan". The other covers English mode, rejecting a flagged value, undo, skip, keypad entry, blocked saves, voice questions and browsers without speech recognition.

```bash
pip install playwright && playwright install chromium
docker compose down -v && docker compose up -d    # start from the demo data
python e2e/voice_fitting_test.py && python e2e/voice_edges_test.py
```

Interactive API docs: http://localhost:3000/api/docs

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Liveness and database check (used by the Docker healthcheck) |
| `GET` | `/api/meta` | Garment checklists, field labels, statuses, active providers |
| `POST` | `/api/parse` | One utterance + screen context → actions, warnings, spoken reply (never saves) |
| `POST` | `/api/stt` | Audio clip → transcript (only when a server STT key is set; otherwise `503` with `fallback: browser`) |
| `POST` | `/api/tts` | Text → WAV (only with `SARVAM_API_KEY`; otherwise `503`) |
| `POST` | `/api/ask` | Spoken question on the Today screen → answer |
| `GET/POST` | `/api/customers`, `/api/customers/{id}`, `/api/customers/{id}/latest` | Search, create, history, last values |
| `GET/POST/PATCH` | `/api/orders`, `/api/orders/{id}` | List, create (validated), update status/dates/amounts |
| `GET` | `/api/summary` | Counts for the Today board |

## Privacy and trust

- The microphone opens only when the tailor taps it, shows a clear listening state, and pauses by itself after 2½ minutes of silence.
- **Audio is never stored.** Only the recognised words are kept with the order, so every number can be traced back to what was said.
- Browser speech recognition in Chrome sends audio to Google's speech service. With `SARVAM_API_KEY`, short clips go to Sarvam AI instead. Settings explains this to the user.
- API keys live only in the server environment. The browser talks to the Naap server only, with a strict Content-Security-Policy and `Permissions-Policy: microphone=(self)`.
- All input is validated on the server (Pydantic), and parse results are only suggestions until the tailor confirms the save.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "This browser has no speech recognition" | Use Chrome or Edge. Firefox has no Web Speech recognition, so type instead or set `SARVAM_API_KEY` to use server speech |
| Mic permission blocked | Click the lock icon in the address bar, allow the microphone, then tap the mic again |
| Mic does not work from another device on your Wi-Fi | Browsers allow the microphone only on `localhost` or HTTPS. Open the app on the same machine, or put it behind HTTPS |
| "Browser speech needs an internet connection" | Chrome's recogniser is a cloud service. Check the connection, type instead, or use a Sarvam key |
| Port 3000 is in use | Change the left side of `ports` in `docker-compose.yml`, e.g. `"3001:3000"` |
| Hindi replies are silent | The device has no Hindi voice. Naap falls back to an English-Indian voice reading a romanised reply, and a Sarvam key gives a natural Hindi voice |
| Start again with clean demo data | `docker compose down -v && docker compose up` |

## Known limitations

- Speech languages are Hindi (including Hinglish) and Indian English. The vocabulary is data in `lexicon.py`, so adding Marathi, Bengali or Tamil numerals and field names is a data change, but it has not been done yet.
- The rule engine understands the shop vocabulary listed above. Unusual phrasings are reported as "not understood" rather than guessed, unless an LLM key is set.
- With no keys, recognition depends on the browser's cloud speech service, so it needs internet. A fully offline speech model is on the roadmap.
- Single shop, single device, no login. Data is a SQLite file on the Docker volume.
- The Sarvam, Gemini and OpenAI-compatible adapters are tested against mocked HTTP responses in `backend/tests/test_providers.py`. Exercising them live needs your own keys.

## Roadmap

1. Marathi, Bengali, Tamil and Telugu numerals and field names, starting with the states that have the most tailors.
2. An installable offline PWA with on-device speech, so measuring keeps working in low-connectivity markets.
3. Customer-facing WhatsApp updates (ready, trial, balance due) through the WhatsApp Business API.
4. Multi-device shops (master + karigar), and pattern-ready measurement exports.
5. Order history as an income record that tailors can use for Mudra / SHG credit.

## License

MIT. See [LICENSE](LICENSE).
