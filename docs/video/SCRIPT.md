# Naap demo video: script and storyboard (2:58)

**Rendered scenes** (in `scenes/`, 1920×1080, 30 fps): `hook`, `problem`, `intro`, `tech`, `impact`, `outro`. **The live demo (0:45–2:05) is your own screen recording** of the real app, with your real voice speaking to it. Nothing in it is simulated.

Narration is English, so judges who don't read Hindi can follow. The commands you speak to the app are in Hindi, because that is the point. Read the narration at a calm pace (about 150 words a minute). The timings below match `naap_captions.srt`.

---

## 0:00–0:10 · Hook · `scenes/hook.mp4`
**Picture:** On an ink-blue background, a yellow measuring tape slides in. The spoken numbers appear one at a time, and the tape slides under the red line to each: साढ़े चौदह → 14½, छत्तीस → 36, पौने पंद्रह → 14¾. Then: *"Both hands on the tape. The numbers go into memory."*

> **VO:** "Saadhe chaudah. Chhattees. Paune pandrah. *(beat)* This is how India's tailors measure: both hands on the tape, numbers held in memory."

## 0:10–0:30 · Problem · `scenes/problem.mp4`
**Picture:** Four stats animate in (11M tailors, 71% women, 8 in 10 self-employed, ₹6,000 a month), each with its source. Then the three failures (wrong number, lost page, missed date) and the line about typing apps.

> **VO:** "India has nearly eleven million tailors, mostly women working alone, earning about six thousand rupees a month. A blouse needs eight or more numbers, scribbled between measurements. One wrong number means a remake. A lost page means measuring again. And typing apps make her put the tape down after every number."

## 0:30–0:45 · Product introduction · `scenes/intro.mp4`
**Picture:** The wordmark नाप Naap. Real app screens crossfade with a slow push-in (Today board, the measuring screen, customer history, an order slip), next to three short lines.

> **VO:** "Naap is a measurement book that writes itself. She taps once, keeps both hands on the tape, and talks the way she always has. *(beat)* Here it is, live, running locally with docker compose and no API keys."

## 0:45–2:05 · LIVE DEMO · **your recording** (target 80 s, fine anywhere from 70 to 90 s)
Record in Chrome at `localhost:3000`, starting from fresh demo data (`docker compose down -v && docker compose up`). Speak each line, wait for the chime and the reply, then say the next. **Bold** marks what you say to the app; *italics* mark what the narration says over it in the final cut.

| ~Time | You do / say (to the app) | On screen | Narration over it (record later) |
|---|---|---|---|
| 0:45 | Open **नया नाप लें**, tap the mic once | Mic turns yellow, waveform moves | |
| 0:46 | **"सुनीता जी का ब्लाउज"** | Sunita Sharma found; "last blouse fitting" banner | *"Naap finds Sunita, in either script, and loads her last fitting."* |
| 0:54 | **"लंबाई साढ़े चौदह"** | Tape slides to 14½; chime; "लंबाई साढ़े चौदह" read back | |
| 0:57 | **"छाती छत्तीस, कमर तेईस"** | Waist row turns red. The app asks "कमर तेईस? पिछली बार बत्तीस था। सही है?" | |
| 1:05 | **"नहीं, बत्तीस"** | Waist becomes 32 | *"Every number is checked against the last fitting, before the fabric is cut."* |
| 1:12 | **"ऊपर की छाती चौंतीस, कंधा पौने पंद्रह"** | 34, 14¾ | |
| 1:17 | **"बांह लंबाई दस, गोला बारह, आर्महोल सवा सोलह"** | 10, 12, 16¼ | |
| 1:23 | **"गला आगे सात पीछे नौ, पॉइंट दस"** | 7, 9, 10. All 11 filled | *"Each number lands in the right field, with a chime and a read-back. She never has to look."* |
| 1:33 | **"डिलीवरी पंद्रह तारीख, दाम साढ़े छह सौ, दो सौ एडवांस"** | Delivery date, ₹650, ₹200 | |
| 1:39 | **"सेव करो"** … **"हाँ"** | Confirm sheet, then the order slip | *"The order is saved, with a printable slip and a WhatsApp message for the customer."* |
| 1:45 | Click **ग्राहक को WhatsApp करें** (show the message for 2 s, then close the tab), then click **आज** | WhatsApp opens with the Hindi message | |
| 1:51 | Tap **बोलकर पूछिए** mic: **"आज किसकी डिलीवरी है?"** | The answer is spoken and shown; the rows highlight | *"And the whole shop's day is one question away."* |
| 2:05 | End the recording | | |

If a phrase is misheard, keep going and correct it by voice ("नहीं, बत्तीस"). That *is* the product working, and it looks authentic.

## 2:05–2:30 · Technology · `scenes/tech.mp4`
**Picture:** Four boxes build up (Hear, Understand, Check, Confirm). Below them, the dashed "Optional LLM assist" box and the engineering facts.

> **VO:** "Speech comes from the browser for free, or from Sarvam for Indian accents. A deterministic Hinglish engine turns every phrase into fields, and keeps the words each number came from. Each value is checked against the garment's usual range and the customer's last fitting. An optional LLM helps with notes, but it can never invent a measurement."

## 2:30–2:50 · Impact and vision · `scenes/impact.mp4`

> **VO:** "For a tailor earning six thousand rupees a month, one avoided remake can be worth more than a month of Naap. Next: Marathi, Bengali, Tamil and Telugu, and offline speech for low-connectivity markets, rolled out through the tailoring schools and self-help groups where tailors already learn."

## 2:50–2:58 · Close · `scenes/outro.mp4`

> **VO:** "Hands on the tape. Naap writes it down."

---

### Word count and claims check
- Narration is about 270 words, which fits 2:58 with the live demo audio.
- Every product claim in the narration is implemented in the repo, and you show it live in the demo. Market figures come from Data For India / PLFS 2025. "One avoided remake can be worth more than a month of Naap" compares a remake against the planned ₹99/month price; it is phrased as a possibility, not a measured result.
