# YouTube upload copy

**Title**
Naap (नाप): tailors speak the measurements, the book writes itself | Scaler × Wispr Flow Hackathon

**Description**
India has nearly 11 million custom tailors, most of them women working alone. Measurements are spoken the Indian way ("saadhe chaudah", "paune pandrah") while both hands are on the tape, then written from memory into a paper register. Naap is a voice-first, hands-free measurement book: tap once, speak, and every number lands in the right field, gets read back, and is checked against the customer's last fitting before the fabric is cut.

What you see in this video (all running locally with `docker compose up`, no API keys):
• Continuous Hindi/Hinglish dictation in Chrome, one tap per fitting
• Indian number grammar: saadhe, paune, sawa, dedh, dhai, in Devanagari or Latin script
• A number that changed since the last fitting, caught and corrected by voice
• Delivery date, price and advance by voice; "save" and "haan" create the order
• Printable slip and WhatsApp message; voice questions on the delivery board

Chapters
0:00 The problem, in one tape measure
0:10 11 million tailors, one paper register
0:30 Naap
0:45 Live demo: a full blouse fitting by voice
2:05 How it works
2:30 Impact and what's next
2:50 Close

Tech: React + TypeScript, FastAPI, SQLite, browser speech recognition (default), optional Sarvam Saaras/Bulbul and Gemini, one Docker container.
Code: <your GitHub repo link>
Data: Data For India / PLFS Jan–Dec 2025 (custom tailoring workforce).

Built for the Scaler × Wispr Flow "Build for Bharat" hackathon, Round 2, theme: Livelihoods and small business.

**Tags**
voice AI, Hindi speech recognition, Hinglish, tailor app, measurement book, Build for Bharat, Wispr Flow, Scaler hackathon, voice first, small business India, Sarvam AI
