"""Spoken questions on the home screen.

    "aaj kiski delivery hai?"      -> orders due today
    "kal kya dena hai"             -> orders due tomorrow
    "kaun se order late hain"      -> overdue orders
    "kitne order baaki hain"       -> open orders count
    "Sunita ka naap"               -> open Sunita's measurement card
    "naya naap" / "new order"      -> start measuring
"""

from __future__ import annotations

from datetime import timedelta

from . import db
from .nlu.dates import speak_date, today_ist
from .nlu.lexicon import GARMENTS
from .nlu.parser import normalize
from .nlu.translit import phonetic_key

TODAY = {"aaj", "today", "आज"}
TOMORROW = {"kal", "tomorrow", "कल"}
LATE = {"late", "overdue", "der", "deri", "pending", "लेट", "देर", "देरी", "pichhe", "बाकी"}
COUNT = {"kitne", "kitna", "how", "many", "count", "कितने", "कितना", "total"}
MEASURE = {"naap", "measurement", "measurements", "size", "नाप", "माप", "साइज"}
NEW = {"naya", "nayi", "new", "start", "नया", "नई", "shuru", "शुरू", "lena", "लेना"}
STOP = TODAY | TOMORROW | LATE | COUNT | MEASURE | NEW | {
    "ka", "ki", "ke", "का", "की", "के", "hai", "है", "dikhao", "दिखाओ", "batao", "बताओ", "kya", "क्या", "order",
    "orders", "ऑर्डर", "delivery", "डिलीवरी", "kiski", "किसकी", "kiska", "किसका", "show", "me", "the", "of",
    "ji", "जी", "please", "open", "kholo", "खोलो"}


def _orders_line(orders: list[dict], lang: str) -> str:
    parts = []
    for o in orders[:5]:
        g = GARMENTS.get(o["garment"])
        garment = (g.hi if lang == "hi" else g.en) if g else o["garment"]
        who = (o["customer_spoken"] or o["customer_name"]) if lang == "hi" else o["customer_name"]
        parts.append(f"{who} ({garment})")
    return ", ".join(parts)


def answer(text: str, lang: str = "hi") -> dict:
    tokens = normalize(text).split()
    words = set(tokens)
    keys = {phonetic_key(t) for t in tokens}
    today = today_ist()
    open_orders = [o for o in db.list_orders() if o["status"] != "delivered"]

    def has(group: set[str]) -> bool:
        return bool(words & group) or bool(keys & {phonetic_key(g) for g in group if len(g) > 3})

    # "Sunita ka naap"
    if has(MEASURE) and not has(NEW):
        name = " ".join(t for t in tokens if t not in STOP and not t.isdigit())
        if name:
            matches = db.find_customers(name, limit=1)
            if matches:
                c = matches[0]
                say = (f"{c['name_spoken'] or c['name']} का नाप खोल रहा हूँ" if lang == "hi"
                       else f"Opening {c['name']}'s measurements")
                return {"intent": "open_customer", "reply": say, "customer_id": c["id"]}
            return {"intent": "not_found",
                    "reply": f"{name} नाम का ग्राहक नहीं मिला" if lang == "hi" else f"No customer called {name}"}
    if has(NEW) and (has(MEASURE) or words & {"order", "ऑर्डर", "customer", "कस्टमर", "grahak", "ग्राहक"}):
        return {"intent": "new_measurement", "reply": "नया नाप शुरू" if lang == "hi" else "Starting a new fitting"}

    if has(TOMORROW):
        day = today + timedelta(days=1)
        due = [o for o in open_orders if o["delivery_date"] == day.isoformat()]
        when = "कल" if lang == "hi" else "Tomorrow"
    elif has(LATE):
        due = [o for o in open_orders if o["delivery_date"] and o["delivery_date"] < today.isoformat()]
        if not due:
            return {"intent": "overdue", "reply": "कोई ऑर्डर लेट नहीं है" if lang == "hi" else "Nothing is overdue",
                    "order_ids": []}
        line = _orders_line(due, lang)
        return {"intent": "overdue", "order_ids": [o["id"] for o in due],
                "reply": (f"{len(due)} ऑर्डर लेट {'है' if len(due) == 1 else 'हैं'}: {line}" if lang == "hi"
                          else f"{len(due)} overdue: {line}")}
    elif has(COUNT):
        return {"intent": "count", "order_ids": [o["id"] for o in open_orders],
                "reply": (f"{len(open_orders)} ऑर्डर चल रहे हैं" if lang == "hi"
                          else f"{len(open_orders)} orders in progress")}
    else:
        day = today
        due = [o for o in open_orders if o["delivery_date"] == day.isoformat()]
        when = "आज" if lang == "hi" else "Today"
        if not has(TODAY) and not words & {"delivery", "डिलीवरी", "dena", "देना"}:
            return {"intent": "unknown",
                    "reply": ("पूछिए: आज किसकी डिलीवरी है, कौन से ऑर्डर लेट हैं, या सुनीता का नाप" if lang == "hi"
                              else "Try: today's deliveries, overdue orders, or Sunita's measurements")}
    if not due:
        return {"intent": "due", "order_ids": [],
                "reply": f"{when} कोई डिलीवरी नहीं है" if lang == "hi" else f"{when}: no deliveries"}
    line = _orders_line(due, lang)
    date_said = speak_date(today if when in ("आज", "Today") else today + timedelta(days=1), lang)
    return {"intent": "due", "order_ids": [o["id"] for o in due],
            "reply": (f"{when} ({date_said}) {len(due)} डिलीवरी: {line}" if lang == "hi"
                      else f"{when} ({date_said}) {len(due)} deliveries: {line}")}
