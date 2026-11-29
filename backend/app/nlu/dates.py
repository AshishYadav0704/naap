"""Delivery dates the way customers and tailors say them.

    "kal", "parson", "5 din mein", "agle hafte", "15 tareekh",
    "20 December", "shanivaar", "agle somvaar"
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from .numbers import read_number
from .translit import phonetic_key

IST = timezone(timedelta(hours=5, minutes=30))


def today_ist() -> date:
    return datetime.now(IST).date()


MONTHS = {
    1: ("january", "jan", "जनवरी"), 2: ("february", "feb", "फरवरी", "फ़रवरी"), 3: ("march", "mar", "मार्च"),
    4: ("april", "apr", "अप्रैल"), 5: ("may", "मई"), 6: ("june", "jun", "जून"), 7: ("july", "jul", "जुलाई"),
    8: ("august", "aug", "अगस्त"), 9: ("september", "sep", "sept", "सितंबर", "सितम्बर"),
    10: ("october", "oct", "अक्टूबर", "अक्तूबर"), 11: ("november", "nov", "नवंबर", "नवम्बर"),
    12: ("december", "dec", "दिसंबर", "दिसम्बर"),
}
WEEKDAYS = {
    0: ("monday", "somvar", "somvaar", "som", "सोमवार"), 1: ("tuesday", "mangalvar", "mangalvaar", "mangal", "मंगलवार"),
    2: ("wednesday", "budhvar", "budhvaar", "budh", "बुधवार"),
    3: ("thursday", "guruvar", "guruvaar", "veervar", "brihaspativar", "गुरुवार", "वीरवार", "बृहस्पतिवार"),
    4: ("friday", "shukravar", "shukravaar", "shukra", "शुक्रवार"),
    5: ("saturday", "shanivar", "shanivaar", "shani", "शनिवार"),
    6: ("sunday", "ravivar", "ravivaar", "itvaar", "itwar", "रविवार", "इतवार"),
}
HI_MONTH = {1: "जनवरी", 2: "फ़रवरी", 3: "मार्च", 4: "अप्रैल", 5: "मई", 6: "जून", 7: "जुलाई", 8: "अगस्त",
            9: "सितंबर", 10: "अक्टूबर", 11: "नवंबर", 12: "दिसंबर"}
HI_WEEKDAY = {0: "सोमवार", 1: "मंगलवार", 2: "बुधवार", 3: "गुरुवार", 4: "शुक्रवार", 5: "शनिवार", 6: "रविवार"}

TODAY = ("aaj", "today", "आज")
TOMORROW = ("kal", "tomorrow", "कल")
DAY_AFTER = ("parson", "parso", "parsoon", "day after tomorrow", "परसों", "परसो")
DAY_AFTER_2 = ("narson", "नरसों")
DAYS = ("din", "days", "day", "दिन", "dino", "दिनों")
WEEKS = ("hafte", "hafta", "hafton", "week", "weeks", "हफ्ते", "हफ़्ते", "हफ्ता", "सप्ताह")
NEXT = ("agle", "agla", "next", "अगले", "अगला", "आने")
DATE_WORDS = ("tareekh", "tarikh", "tarik", "date", "तारीख", "तारीख़", "तारिख")


def _match(word: str, options) -> bool:
    if word in options:
        return True
    k = phonetic_key(word)
    return any(phonetic_key(o) == k for o in options if " " not in o and len(o) > 3)


def _month(word: str) -> int | None:
    for m, names in MONTHS.items():
        if word in names:
            return m
    return None


def _weekday(word: str) -> int | None:
    for d, names in WEEKDAYS.items():
        if word in names or (len(word) > 4 and _match(word, names)):
            return d
    return None


def parse_date(tokens: list[str], i: int, today: date | None = None) -> tuple[date, int, int] | None:
    """Find a date expression starting at or shortly after tokens[i].

    Returns (date, start, end) or None. Only looks a few tokens ahead so a
    measurement later in the sentence is never mistaken for a date.
    """
    today = today or today_ist()
    n = len(tokens)
    for s in range(i, min(i + 4, n)):
        w = tokens[s]
        if w in TODAY:
            return today, s, s + 1
        if w in TOMORROW:
            return today + timedelta(days=1), s, s + 1
        if " ".join(tokens[s:s + 3]) == "day after tomorrow":
            return today + timedelta(days=2), s, s + 3
        if _match(w, DAY_AFTER):
            return today + timedelta(days=2), s, s + 1
        if _match(w, DAY_AFTER_2):
            return today + timedelta(days=3), s, s + 1
        nxt = s + 1 < n and _match(w, NEXT)
        wd = _weekday(tokens[s + 1]) if nxt else _weekday(w)
        if wd is not None:
            # upcoming weekday; "agle shanivaar" skips one that is a day away
            ahead = (wd - today.weekday()) % 7 or 7
            if nxt:
                return today + timedelta(days=ahead if ahead >= 2 else ahead + 7), s, s + 2
            return today + timedelta(days=ahead), s, s + 1
        if nxt and s + 1 < n and _match(tokens[s + 1], WEEKS):
            return today + timedelta(days=7), s, s + 2
        num = read_number(tokens, s)
        if num and 0 < num.value == int(num.value):
            val, e = int(num.value), num.end
            if e < n and _match(tokens[e], DAYS):
                return today + timedelta(days=val), s, e + 1
            if e < n and _match(tokens[e], WEEKS):
                return today + timedelta(days=7 * val), s, e + 1
            if e < n and (_month(tokens[e]) is not None):
                month = _month(tokens[e])
                try:
                    d = date(today.year, month, val)
                except ValueError:
                    return None
                if d < today:
                    d = date(today.year + 1, month, val)
                return d, s, e + 1
            if e < n and _match(tokens[e], DATE_WORDS) and 1 <= val <= 31:
                return _day_of_month(today, val), s, e + 1
        if _match(w, DATE_WORDS) and s + 1 < n:
            num = read_number(tokens, s + 1)
            if num and 1 <= num.value <= 31 and num.value == int(num.value):
                return _day_of_month(today, int(num.value)), s, num.end
        if _match(w, WEEKS) and s > 0 and tokens[s - 1] in ("ek", "एक", "1"):
            return today + timedelta(days=7), s - 1, s + 1
    return None


def _day_of_month(today: date, day: int) -> date:
    year, month = today.year, today.month
    for _ in range(3):
        try:
            d = date(year, month, day)
            if d >= today:
                return d
        except ValueError:
            pass
        month += 1
        if month > 12:
            month, year = 1, year + 1
    return today + timedelta(days=7)


def speak_date(d: date, lang: str = "hi") -> str:
    if lang == "hi":
        return f"{d.day} {HI_MONTH[d.month]}, {HI_WEEKDAY[d.weekday()]}"
    return d.strftime("%a %d %b").replace(" 0", " ")
