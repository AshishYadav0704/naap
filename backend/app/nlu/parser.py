"""Turns one spoken utterance into actions for the measuring screen.

The parser is deterministic: every number it emits can be traced to the words
it came from (the `evidence` field). It never invents a measurement.

    "gala aage saat peeche nau"   -> front_neck=7, back_neck=9
    "baanh lambai 10 gola 12"     -> sleeve_length=10, sleeve_round=12
    "nahi, 34"                    -> correct the last field to 34
    "Priya ji ka blouse"          -> customer Priya, garment blouse
    "delivery 15 tareekh, daam 650, 200 advance"
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass
from dataclasses import field as _field
from datetime import date

from . import lexicon as L
from .dates import parse_date, speak_date, today_ist
from .numbers import english_words, format_value, hindi_words, is_numberish, read_digits, read_number
from .translit import display_name, has_devanagari, levenshtein, phonetic_key


# ------------------------------------------------------------------ models
@dataclass
class Context:
    garment: str = "blouse"
    values: dict[str, float] = _field(default_factory=dict)
    last_field: str | None = None
    awaiting: str | None = None
    pending_save: bool = False
    expected: str | None = None  # the field the screen is asking for next
    previous: dict[str, tuple[float, str]] = _field(default_factory=dict)  # field -> (value, iso date)
    language: str = "hi"
    today: date | None = None


@dataclass
class Action:
    type: str
    field: str | None = None
    value: float | None = None
    text: str | None = None
    evidence: str | None = None
    flags: list[dict] = _field(default_factory=list)
    data: dict = _field(default_factory=dict)

    def as_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v not in (None, [], {})}


@dataclass
class ParseResult:
    transcript: str
    actions: list[Action]
    unparsed: list[str]
    reply: str = ""
    next_field: str | None = None
    engine: str = "rules"

    def as_dict(self) -> dict:
        return {
            "transcript": self.transcript,
            "actions": [a.as_dict() for a in self.actions],
            "unparsed": self.unparsed,
            "reply": self.reply,
            "next_field": self.next_field,
            "engine": self.engine,
        }


# --------------------------------------------------------------- indexing
def _words(phrase: str) -> list[str]:
    return unicodedata.normalize("NFC", phrase.lower()).split()


class _PhraseIndex:
    """Longest-match lookup of (possibly multi-word) phrases in either script."""

    def __init__(self, fuzzy: bool = False):
        self.entries: list[tuple[list[str], list[str], object]] = []
        self.fuzzy = fuzzy

    def add(self, phrase: str, value: object) -> None:
        words = _words(phrase)
        self.entries.append((words, [phonetic_key(w) for w in words], value))

    def match(self, tokens: list[str], keys: list[str], i: int, min_len: int = 1) -> tuple[object, int] | None:
        best: tuple[object, int] | None = None
        for words, wkeys, value in self.entries:
            n = len(words)
            if n < min_len or i + n > len(tokens) or (best and n <= best[1] - i):
                continue
            ok = True
            for k in range(n):
                t, tk, w, wk = tokens[i + k], keys[i + k], words[k], wkeys[k]
                if t == w or (len(w) > 2 and len(tk) > 2 and tk == wk):
                    continue
                if self.fuzzy and len(wk) >= 6 and len(tk) >= 6 and levenshtein(tk, wk) <= 1:
                    continue
                ok = False
                break
            if ok:
                best = (value, i + n)
        return best


def _build() -> dict[str, _PhraseIndex]:
    idx = {name: _PhraseIndex(fuzzy=name in ("field", "garment")) for name in (
        "field", "base", "qual", "garment", "command", "correction", "customer", "new", "honorific", "possessive",
        "phone", "delivery", "price", "advance", "note", "style", "unit", "currency", "filler")}
    for f in L.FIELDS.values():
        for a in f.aliases:
            idx["field"].add(a, f.key)
    for base, words in L.BASE_WORDS.items():
        for w in words:
            idx["base"].add(w, base)
    for qual, words in L.QUALIFIER_WORDS.items():
        for w in words:
            idx["qual"].add(w, qual)
    for g in L.GARMENTS.values():
        for a in g.aliases:
            idx["garment"].add(a, g.key)
    for cmd, words in L.COMMANDS.items():
        for w in words:
            idx["command"].add(w, cmd)
    for w in L.CORRECTION_WORDS:
        idx["correction"].add(w, True)
    simple = {"customer": L.CUSTOMER_WORDS, "new": L.NEW_WORDS, "honorific": L.HONORIFICS,
              "possessive": L.POSSESSIVE, "phone": L.PHONE_WORDS, "delivery": L.DELIVERY_WORDS,
              "price": L.PRICE_WORDS, "advance": L.ADVANCE_WORDS, "note": L.NOTE_WORDS, "style": L.STYLE_HINTS,
              "filler": L.FILLER_WORDS}
    for name, words in simple.items():
        for w in words:
            idx[name].add(w, True)
    for unit, (dev, lat) in L.UNIT_WORDS.items():
        for w in (*dev, *lat):
            idx["unit"].add(w, unit)
    for w in (*L.CURRENCY_WORDS[0], *L.CURRENCY_WORDS[1]):
        idx["currency"].add(w, True)
    return idx


IDX = _build()


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFC", text or "")
    t = t.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    t = t.replace("½", " 1/2 ").replace("¼", " 1/4 ").replace("¾", " 3/4 ")
    t = t.lower()
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t)
    t = re.sub(r"(\d)\s*\.\s*(\d)", r"\1.\2", t)
    t = re.sub(r"(\d)([^\d\s./])", r"\1 \2", t)
    t = re.sub(r"([^\d\s./+])(\d)", r"\1 \2", t)
    t = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", t)
    t = re.sub(r"[,;:!?\"'“”‘’()\[\]{}|।॥\-–—_*#=]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# ------------------------------------------------------------------ parser
def field_label(key: str, lang: str = "hi") -> str:
    f = L.FIELDS.get(key)
    if not f:
        return key
    return f.hi if lang == "hi" else f.en


def _say(value: float, lang: str) -> str:
    return hindi_words(value) if lang == "hi" else english_words(value)


class _Parser:
    def __init__(self, text: str, ctx: Context):
        self.raw = text or ""
        self.ctx = ctx
        self.garment = L.GARMENTS.get(ctx.garment) or L.GARMENTS["blouse"]
        self.tokens = normalize(text).split()
        self.keys = [phonetic_key(t) for t in self.tokens]
        self.actions: list[Action] = []
        self.unparsed: list[tuple[int, str]] = []
        self.current_field: str | None = None
        self.last_base: str | None = None
        self.assigned: list[str] = []
        self.correction = False
        self.pending_reject = False
        self.money_seen = False

    # -- helpers --------------------------------------------------------
    def m(self, kind: str, i: int, min_len: int = 1):
        return IDX[kind].match(self.tokens, self.keys, i, min_len)

    def _span(self, s: int, e: int) -> str:
        return " ".join(self.tokens[s:e])

    def _field_for_garment(self, key: str) -> str:
        """Map generic words to this garment's field (mohri, neck)."""
        if key == "bottom" and "bottom" not in self.garment.order:
            return self.garment.mohri_field
        if key == "front_neck" and "front_neck" not in self.garment.order and "collar" in self.garment.order:
            return "collar"
        return key

    def _next_pending(self) -> str | None:
        filled = set(self.ctx.values) | set(self.assigned)
        if self.ctx.expected and self.ctx.expected not in self.assigned and self.ctx.expected in L.FIELDS:
            return self.ctx.expected
        for f in self.garment.order:
            if f not in filled:
                return f
        return None

    def _is_name_word(self, i: int) -> bool:
        t = self.tokens[i]
        if len(t) < 2 or not (t.isalpha() or has_devanagari(t)) or is_numberish(t):
            return False
        for kind in ("field", "base", "qual", "garment", "command", "customer", "new", "honorific",
                     "possessive", "phone", "delivery", "price", "advance", "note", "unit", "currency", "filler",
                     "correction"):
            if self.m(kind, i):
                return False
        return True

    def _skip_soft(self, i: int) -> int:
        while i < len(self.tokens) and (self.m("filler", i) or self.m("currency", i)) and not is_numberish(self.tokens[i]):
            i += 1
        return i

    # -- main loop ------------------------------------------------------
    def run(self) -> ParseResult:
        n = len(self.tokens)
        i = 0
        while i < n:
            j = self._step(i)
            if j is None:
                self.unparsed.append((i, self.tokens[i]))
                j = i + 1
            i = j
        if self.pending_reject and not self.assigned:
            self.actions.append(Action("reject"))
        return ParseResult(
            transcript=self.raw,
            actions=self.actions,
            unparsed=[t for _, t in self.unparsed],
        )

    def _step(self, i: int) -> int | None:
        # 1. a note swallows the rest of the sentence
        hit = self.m("note", i)
        if hit:
            rest = self._raw_after(hit[1])
            if rest:
                self.actions.append(Action("add_note", text=rest, evidence=self._span(i, len(self.tokens))))
            return len(self.tokens)
        # 2. multi-word commands and fields
        hit = self.m("command", i, min_len=2)
        if hit:
            return self._command(hit[0], i, hit[1])
        hit = self.m("field", i, min_len=2)
        if hit:
            return self._set_field(self._field_for_garment(hit[0]), hit[1])
        # 3. garment, optionally with "Priya ji ka" before it
        hit = self.m("garment", i)
        if hit:
            self._customer_before(i)
            self.actions.append(Action("set_garment", value=None, text=hit[0], evidence=self._span(i, hit[1])))
            self.garment = L.GARMENTS[hit[0]]
            return hit[1]
        # 4. customer name
        if self.m("new", i) and i + 1 < len(self.tokens) and self.m("customer", i + 1):
            return self._customer_after(i + 2, is_new=True)
        hit = self.m("customer", i)
        if hit:
            return self._customer_after(hit[1], is_new=bool(i and self.m("new", i - 1)))
        # 5. phone
        hit = self.m("phone", i)
        if hit:
            k = self._skip_soft(hit[1])
            while k < len(self.tokens) and self.m("phone", k):
                k = self._skip_soft(k + 1)
            digits, end = read_digits(self.tokens, k)
            if len(digits) >= 10:
                self.actions.append(Action("set_phone", text=digits[:10], evidence=self._span(i, end)))
                return end
            return hit[1]
        # 6. delivery date
        hit = self.m("delivery", i)
        if hit:
            found = parse_date(self.tokens, hit[1], self.ctx.today)
            if found:
                d, _s, e = found
                self.actions.append(Action("set_delivery", text=d.isoformat(), evidence=self._span(i, e)))
                return e
            return hit[1]
        found = self._strong_date(i)
        if found:
            return found
        # 7. price / advance
        hit = self.m("price", i)
        if hit:
            num_at = self._skip_soft(hit[1])
            num = read_number(self.tokens, num_at) if num_at < len(self.tokens) else None
            if num:
                self.actions.append(Action("set_price", value=num.value, evidence=self._span(i, num.end)))
                self.money_seen = True
                return self._skip_soft(num.end)
            return hit[1]
        hit = self.m("advance", i)
        if hit:
            num_at = self._skip_soft(hit[1])
            num = read_number(self.tokens, num_at) if num_at < len(self.tokens) else None
            if num:
                self.actions.append(Action("set_advance", value=num.value, evidence=self._span(i, num.end)))
                self.money_seen = True
                return self._skip_soft(num.end)
            return hit[1]
        # 8. base + qualifier ("baanh lambai", "gala aage", "aage ka gala")
        compound = self._compound(i)
        if compound:
            return compound
        # 9. single-word field
        hit = self.m("field", i)
        if hit:
            return self._set_field(self._field_for_garment(hit[0]), hit[1])
        # 10. a qualifier on its own ("peeche 9" after "gala aage 7")
        hit = self.m("qual", i)
        if hit and hit[0] != "length":
            target = self._qualifier_alone(hit[0])
            if target:
                return self._set_field(target, hit[1])
        # 11. numbers
        num = read_number(self.tokens, i)
        if num:
            return self._number(num)
        # 12. single-word commands, corrections, units
        hit = self.m("correction", i)
        if hit:
            self.correction = True
            if self.m("command", i) and self.m("command", i)[0] == "reject":
                self.pending_reject = True
            elif not self._has_number_after(i):
                self.pending_reject = True
            return hit[1]
        hit = self.m("command", i)
        if hit:
            return self._command(hit[0], i, hit[1])
        hit = self.m("unit", i)
        if hit:
            self._apply_unit(hit[0])
            return hit[1]
        if self.m("currency", i) or self.m("filler", i) or self.m("possessive", i) or self.m("honorific", i):
            return i + 1
        if self.m("style", i):
            self.actions.append(Action("add_note", text=self.raw.strip(), evidence=self.tokens[i]))
            return len(self.tokens)
        return None

    # -- pieces -----------------------------------------------------------
    def _raw_after(self, token_index: int) -> str:
        """Original text after the note keyword, so the note keeps its script."""
        keyword = self.tokens[token_index - 1] if token_index else ""
        low = unicodedata.normalize("NFC", self.raw).lower()
        pos = low.find(keyword)
        if pos == -1:
            return " ".join(self.tokens[token_index:])
        return self.raw[pos + len(keyword):].strip(" .,:;-–—")

    def _has_number_after(self, i: int) -> bool:
        return any(read_number(self.tokens, k) for k in range(i + 1, min(i + 4, len(self.tokens))))

    def _command(self, cmd: str, s: int, e: int) -> int:
        if cmd == "new_order":
            self.actions.append(Action(cmd, evidence=self._span(s, e)))
            return self._customer_after(e, is_new=True)
        if cmd == "reject":
            self.correction = True
            if not self._has_number_after(s):
                self.pending_reject = True
            return e
        self.actions.append(Action(cmd, evidence=self._span(s, e)))
        return e

    def _set_field(self, key: str, end: int) -> int:
        self.current_field = key
        if key in ("sleeve_length", "sleeve_round", "sleeve_opening"):
            self.last_base = "sleeve"
        elif key in ("front_neck", "back_neck", "collar"):
            self.last_base = "neck"
        elif key in ("chest", "upper_chest"):
            self.last_base = "chest"
        # "kamar" with nothing after it: focus that field
        nxt = self._skip_soft(end)
        if nxt >= len(self.tokens) or not read_number(self.tokens, nxt):
            if nxt >= len(self.tokens) or not (self.m("field", nxt) or self.m("qual", nxt)):
                self.actions.append(Action("focus_field", field=key, evidence=self._span(end - 1, end)))
        return end

    def _compound(self, i: int) -> int | None:
        n = len(self.tokens)
        base = self.m("base", i)
        if base:
            k = i + 1 + (1 if i + 1 < n and self.m("possessive", i + 1) else 0)
            qual = self.m("qual", k) if k < n else None
            if qual and (base[0], qual[0]) in L.COMPOUNDS:
                return self._set_field(self._field_for_garment(L.COMPOUNDS[(base[0], qual[0])]), qual[1])
            self.last_base = base[0]
            default = {"sleeve": "sleeve_length", "neck": self.garment.default_neck, "chest": "chest"}[base[0]]
            return self._set_field(self._field_for_garment(default), base[1])
        qual = self.m("qual", i)
        if qual:
            k = qual[1] + (1 if qual[1] < n and self.m("possessive", qual[1]) else 0)
            base = self.m("base", k) if k < n else None
            if base and (base[0], qual[0]) in L.COMPOUNDS:
                self.last_base = base[0]
                return self._set_field(self._field_for_garment(L.COMPOUNDS[(base[0], qual[0])]), base[1])
        return None

    def _qualifier_alone(self, qual: str) -> str | None:
        if self.last_base and (self.last_base, qual) in L.COMPOUNDS:
            return self._field_for_garment(L.COMPOUNDS[(self.last_base, qual)])
        if qual in ("front", "back") and "front_neck" in self.garment.order:
            return "front_neck" if qual == "front" else "back_neck"
        if qual == "opening":
            return self.garment.mohri_field
        return None

    def _strong_date(self, i: int) -> int | None:
        t = self.tokens[i]
        if t in ("kal", "कल", "aaj", "आज"):  # too ambiguous without "delivery"
            return None
        if self.current_field:  # "kamar 32" must never become a date
            return None
        found = parse_date(self.tokens, i, self.ctx.today)
        if found and found[1] == i:
            d, _s, e = found
            # a bare number followed by "din/tareekh/December" is a date
            self.actions.append(Action("set_delivery", text=d.isoformat(), evidence=self._span(i, e)))
            return e
        return None

    def _number(self, num) -> int:
        end = num.end
        after = self._skip_soft(end)
        # money: "200 advance", "650 rupaye"
        if after < len(self.tokens) and self.m("advance", after):
            self.actions.append(Action("set_advance", value=num.value, evidence=self._span(num.start, after + 1)))
            self.money_seen = True
            return after + 1
        currency_follows = end < len(self.tokens) and self.m("currency", end)
        if currency_follows and not self.current_field:
            if after < len(self.tokens) and self.m("price", after):
                after += 1
            self.actions.append(Action("set_price", value=num.value, evidence=self._span(num.start, after)))
            self.money_seen = True
            return after
        # which field does this number belong to?
        was_correction = self.correction
        target = None
        how = "explicit"
        if self.current_field:
            target = self.current_field
            self.current_field = None
        elif self.correction and (self.ctx.awaiting or self.assigned or self.ctx.last_field):
            how = "correction"
            target = self.ctx.awaiting or (self.assigned[-1] if self.assigned else self.ctx.last_field)
            # a correction replaces the earlier value from this same sentence
            if target in self.assigned:
                self.actions = [a for a in self.actions if not (a.type == "set_measurement" and a.field == target)]
                self.assigned.remove(target)
        elif self.ctx.awaiting and not self.assigned:
            target = self.ctx.awaiting
            how = "awaiting"
        else:
            how = "next"
            if num.weak and len(self.tokens) > 1:
                return end  # "kar do", "ek customer": not a measurement
            if num.value >= 100:
                self.unparsed.append((num.start, self._span(num.start, end)))
                return end
            target = self._next_pending()
        if target is None:
            self.unparsed.append((num.start, self._span(num.start, end)))
            return end
        unit_hit = self.m("unit", end) if end < len(self.tokens) else None
        value, flags = num.value, []
        if unit_hit and unit_hit[0] == "cm":
            value = round(num.value / 2.54 * 8) / 8
            flags.append({"code": "converted", "severity": "info",
                          "message": f"{format_value(num.value)} cm → {format_value(value)} in"})
        if unit_hit:
            end = unit_hit[1]
        self.actions.append(Action("set_measurement", field=target, value=value,
                                   evidence=self._span(num.start, end), flags=flags,
                                   data={"correction": was_correction, "assigned_by": how}))
        self.assigned.append(target)
        self.correction = False
        self.pending_reject = False
        return end

    def _apply_unit(self, unit: str) -> None:
        if unit != "cm":
            return
        for a in reversed(self.actions):
            if a.type == "set_measurement" and not any(f["code"] == "converted" for f in a.flags):
                original = a.value
                a.value = round(original / 2.54 * 8) / 8
                a.flags.append({"code": "converted", "severity": "info",
                                "message": f"{format_value(original)} cm → {format_value(a.value)} in"})
                return

    def _customer_after(self, i: int, is_new: bool) -> int:
        i = self._skip_soft(i)
        start, names = i, []
        while i < len(self.tokens) and len(names) < 3 and self._is_name_word(i):
            names.append(self.tokens[i])
            i += 1
        if i < len(self.tokens) and self.m("honorific", i):
            i += 1
        if names:
            self._emit_customer(names, is_new, start, i)
        return i

    def _customer_before(self, garment_at: int) -> None:
        """'Priya ji ka blouse' / 'प्रिया की कुर्ती'."""
        j = garment_at - 1
        if j < 0 or not self.m("possessive", j):
            return
        j -= 1
        if j >= 0 and self.m("honorific", j):
            j -= 1
        pending = {idx for idx, _ in self.unparsed}
        names = []
        while j >= 0 and j in pending and len(names) < 3 and self._is_name_word(j):
            names.insert(0, self.tokens[j])
            j -= 1
        if names:
            self.unparsed = [(k, t) for k, t in self.unparsed if self.tokens[k] not in names or k <= j]
            self._emit_customer(names, False, j + 1, garment_at)

    def _emit_customer(self, names: list[str], is_new: bool, s: int, e: int) -> None:
        spoken = " ".join(names)
        raw_words = [w.strip(".,;:!?।\"'") for w in self.raw.split() if normalize(w) in names]
        original = " ".join(raw_words) if len(raw_words) == len(names) else spoken
        self.actions.append(Action("set_customer", text=display_name(original), evidence=self._span(s, e),
                                   data={"spoken": original, "is_new": is_new}))


def parse_raw(text: str, ctx: Context) -> ParseResult:
    """Actions only; call finalize() after adding customer history to ctx."""
    return _Parser(text, ctx).run()


def parse(text: str, ctx: Context | None = None) -> ParseResult:
    ctx = ctx or Context()
    return finalize(parse_raw(text, ctx), ctx)


# ---------------------------------------------------------------- checking
def check_measurement(field_key: str, value: float, ctx: Context) -> list[dict]:
    """Warnings that make a tailor look twice before cutting cloth."""
    flags: list[dict] = []
    garment = L.GARMENTS.get(ctx.garment) or L.GARMENTS["blouse"]
    label_en = L.FIELDS[field_key].en if field_key in L.FIELDS else field_key
    rng = garment.range_of(field_key)
    if rng:
        lo, hi = rng
        if value < lo or value > hi:
            flag = {"code": "range", "severity": "warn",
                    "message": f"{label_en} {format_value(value)} in is outside the usual {format_value(lo)}–{format_value(hi)} in for a {garment.en.lower()}"}
            for guess in (value / 10, value / 100):
                if lo <= guess <= hi and guess * 4 == int(guess * 4):
                    flag["suggestion"] = guess
                    flag["message"] += f". Did you mean {format_value(guess)}?"
                    break
            flags.append(flag)
    elif field_key in L.FIELDS:
        flags.append({"code": "extra", "severity": "info",
                      "message": f"{label_en} is not on the {garment.en.lower()} checklist; saved as an extra"})
    prev = ctx.previous.get(field_key)
    if prev:
        old, when = prev
        if abs(value - old) >= max(1.5, 0.06 * old):
            flags.append({"code": "history", "severity": "warn", "previous": old, "previous_date": when,
                          "message": f"Last time {format_value(old)} in ({when})"})
    return flags


def finalize(result: ParseResult, ctx: Context) -> ParseResult:
    """Add warnings, the spoken reply and the next field to ask for."""
    lang = ctx.language
    garment = ctx.garment
    for a in result.actions:
        if a.type == "set_garment" and a.text:
            garment = a.text
    gctx = Context(**{**ctx.__dict__, "garment": garment})
    values = dict(ctx.values)
    parts: list[str] = []
    question = ""
    for a in result.actions:
        if a.type == "set_measurement" and a.field:
            a.flags = [f for f in a.flags if f["code"] == "converted"] + check_measurement(a.field, a.value, gctx)
            values[a.field] = a.value
            label = field_label(a.field, lang)
            warn = next((f for f in a.flags if f["severity"] == "warn"), None)
            if warn and not question:
                if lang == "hi":
                    if warn["code"] == "history":
                        question = f"{label} {_say(a.value, lang)}? पिछली बार {_say(warn['previous'], lang)} था। सही है?"
                    elif "suggestion" in warn:
                        question = f"{label} {format_value(a.value)}? क्या {_say(warn['suggestion'], lang)} है?"
                    else:
                        question = f"{label} {_say(a.value, lang)}? यह असामान्य लग रहा है। सही है?"
                else:
                    if warn["code"] == "history":
                        question = f"{label} {_say(a.value, lang)}? Last time it was {_say(warn['previous'], lang)}. Is that right?"
                    elif "suggestion" in warn:
                        question = f"{label} {format_value(a.value)}? Did you mean {_say(warn['suggestion'], lang)}?"
                    else:
                        question = f"{label} {_say(a.value, lang)}? That looks unusual. Is that right?"
                a.data["needs_confirmation"] = True
            else:
                parts.append(f"{label} {_say(a.value, lang)}")
        elif a.type == "set_delivery" and a.text:
            d = date.fromisoformat(a.text)
            parts.append(("डिलीवरी " if lang == "hi" else "Delivery ") + speak_date(d, lang))
        elif a.type == "set_price" and a.value is not None:
            parts.append((f"दाम {format_value(a.value)} रुपये" if lang == "hi" else f"Price ₹{format_value(a.value)}"))
        elif a.type == "set_advance" and a.value is not None:
            parts.append((f"एडवांस {format_value(a.value)} रुपये" if lang == "hi" else f"Advance ₹{format_value(a.value)}"))
        elif a.type == "set_customer" and a.text:
            spoken = a.data.get("spoken") or a.text
            parts.append(f"{spoken} जी" if lang == "hi" else a.text)
        elif a.type == "set_garment" and a.text:
            g = L.GARMENTS[a.text]
            parts.append(g.hi if lang == "hi" else g.en)
        elif a.type == "set_phone" and a.text:
            parts.append(("फ़ोन " if lang == "hi" else "Phone ") + " ".join(a.text[k:k + 5] for k in (0, 5)))
        elif a.type == "add_note":
            parts.append("नोट लिख लिया" if lang == "hi" else "Note added")
        elif a.type == "readback":
            parts.append(readback(values, garment, lang))
        elif a.type == "undo":
            parts.append("पिछला हटा दिया" if lang == "hi" else "Removed the last entry")
        elif a.type == "focus_field" and a.field:
            parts.append(f"{field_label(a.field, lang)}?")
    order = (L.GARMENTS.get(garment) or L.GARMENTS["blouse"]).order
    result.next_field = next((f for f in order if f not in values), None)
    if question:
        parts.append(question)
    if not parts and not result.actions:
        parts.append("माफ़ कीजिए, नाप समझ नहीं आया" if lang == "hi" else "Sorry, I didn't catch a measurement")
    result.reply = ", ".join(p for p in parts if p)
    return result


def readback(values: dict[str, float], garment: str, lang: str = "hi") -> str:
    g = L.GARMENTS.get(garment) or L.GARMENTS["blouse"]
    said = [f"{field_label(f, lang)} {_say(values[f], lang)}" for f in g.order if f in values]
    said += [f"{field_label(f, lang)} {_say(v, lang)}" for f, v in values.items() if f not in g.order]
    missing = [field_label(f, lang) for f in g.order if f not in values]
    out = ", ".join(said) if said else ("अभी कोई नाप नहीं" if lang == "hi" else "No measurements yet")
    if missing:
        out += (". बाकी: " if lang == "hi" else ". Still to take: ") + ", ".join(missing)
    return out
