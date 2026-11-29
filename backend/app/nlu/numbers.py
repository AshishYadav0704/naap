"""Reads numbers the way they are spoken in Indian shops.

    "saadhe chaudah"   -> 14.5        "paune pandrah"  -> 14.75
    "sawa 15"          -> 15.25       "dedh sau"       -> 150
    "14 aur aadha"     -> 14.5        "14 point 5"     -> 14.5
    "aath sau pachaas" -> 850         "thirty six"     -> 36
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .lexicon import (
    AND_WORDS, ENGLISH_NUMBERS, ENGLISH_TENS, FRACTION_PREFIX, FRACTION_VALUE, HINDI_NUMBERS, MULTIPLIERS,
    POINT_WORDS,
)
from .translit import phonetic_key

_NUM_RE = re.compile(r"^\d+(?:\.\d+)?$")
_FRAC_RE = re.compile(r"^(\d+)/(\d+)$")
_DECIMAL_TAIL_RE = re.compile(r"^\.\d+$")

# Words that are numbers but also everyday words ("do" = two / "give").
WEAK_VALUES_RAW = {"ek", "एक", "do", "दो", "saath", "sath", "साठ", "so", "सो", "sau", "सौ", "na"}


def _index(table: dict, extra_latin: bool = True) -> tuple[dict[str, float], dict[str, float]]:
    exact: dict[str, float] = {}
    keyed: dict[str, float] = {}
    for value, (dev, lat) in table.items():
        for w in dev:
            exact[w] = value
        for w in lat:
            exact[w.lower()] = value
            if extra_latin:
                keyed.setdefault(phonetic_key(w), value)
    return exact, keyed


_NUM_EXACT, _NUM_KEY = _index(HINDI_NUMBERS)
for _w, _v in ENGLISH_NUMBERS.items():
    _NUM_EXACT[_w] = _v
_MULT_EXACT, _MULT_KEY = _index(MULTIPLIERS)
_PRE_EXACT, _PRE_KEY = _index(FRACTION_PREFIX)
_FVAL_EXACT, _FVAL_KEY = _index(FRACTION_VALUE)
_AND = set(AND_WORDS[0]) | set(AND_WORDS[1])
_POINT = set(POINT_WORDS[0]) | set(POINT_WORDS[1])
# Keys that collide with ordinary words must match exactly, never by key.
for _amb in ("so", "na", "or", "n"):
    _MULT_KEY.pop(phonetic_key(_amb), None)


def _lookup(word: str, exact: dict, keyed: dict) -> float | None:
    if word in exact:
        return exact[word]
    if keyed:
        return keyed.get(phonetic_key(word))
    return None


def word_number(word: str) -> float | None:
    """Value of a single number word or digit token, else None."""
    if _NUM_RE.match(word):
        return float(word)
    m = _FRAC_RE.match(word)
    if m and int(m.group(2)) != 0:
        return int(m.group(1)) / int(m.group(2))
    return _lookup(word, _NUM_EXACT, _NUM_KEY)


def is_multiplier(word: str) -> float | None:
    return _lookup(word, _MULT_EXACT, _MULT_KEY)


def is_prefix(word: str) -> float | None:
    return _lookup(word, _PRE_EXACT, _PRE_KEY)


def is_fraction_value(word: str) -> float | None:
    return _lookup(word, _FVAL_EXACT, _FVAL_KEY)


def is_numberish(word: str) -> bool:
    return any(f(word) is not None for f in (word_number, is_multiplier, is_prefix, is_fraction_value))


@dataclass
class NumberMatch:
    value: float
    start: int
    end: int  # exclusive
    weak: bool


def _read_base(tokens: list[str], i: int) -> tuple[float, int, bool] | None:
    """A plain number: digits, a Hindi word, an English compound or dedh/dhai."""
    if i >= len(tokens):
        return None
    w = tokens[i]
    fv = is_fraction_value(w)
    if fv is not None and fv >= 1:  # dedh, dhai stand alone
        return fv, i + 1, False
    v = word_number(w)
    if v is None:
        if fv is not None:  # "aadha" / "pauna" on its own
            return fv, i + 1, False
        return None
    weak = w in WEAK_VALUES_RAW
    j = i + 1
    # English "thirty six"
    if v in ENGLISH_TENS and w in ENGLISH_NUMBERS and j < len(tokens):
        u = ENGLISH_NUMBERS.get(tokens[j])
        if u is not None and 0 < u < 10:
            return v + u, j + 1, False
    return v, j, weak


def read_number(tokens: list[str], i: int) -> NumberMatch | None:
    """Read the longest number starting at tokens[i]."""
    n = len(tokens)
    j = i
    prefix = is_prefix(tokens[j]) if j < n else None
    if prefix is not None:
        j += 1
    base = _read_base(tokens, j)
    if base is None:
        return None
    value, j, weak = base
    if prefix is not None:
        value += prefix
        weak = False

    # multipliers: "aath sau pachaas", "ek hazaar do sau", "dedh sau"
    total = 0.0
    while j < n:
        mult = is_multiplier(tokens[j])
        if mult is None:
            break
        weak = False
        j += 1
        if mult >= 1000:
            total += value * mult
            value = 0.0
            nxt = read_number(tokens, j) if j < n else None
            if nxt and nxt.value < mult:
                value = nxt.value
                j = nxt.end
            break
        value *= mult
        nxt = _read_base(tokens, j) if j < n else None
        if nxt and nxt[0] < 100 and is_multiplier(tokens[nxt[1]] if nxt[1] < n else "") is None:
            value += nxt[0]
            j = nxt[1]
    value += total

    # fractional tails: "aur aadha", "and a half", "point 5", "1/2", ".5"
    if j < n:
        k = j
        if tokens[k] in _AND:
            k += 1
            if k < n and tokens[k] in ("a", "ek"):
                k += 1
        if k < n:
            fv = is_fraction_value(tokens[k])
            if fv is not None and fv < 1:
                return NumberMatch(value + fv, i, k + 1, False)
            if tokens[k] in ("three", "teen") and k + 1 < n and tokens[k + 1] in ("quarter", "quarters"):
                return NumberMatch(value + 0.75, i, k + 2, False)
        if tokens[j] in _POINT and j + 1 < n:
            k = j + 1
            if tokens[k].isdigit():
                return NumberMatch(value + float("0." + tokens[k]), i, k + 1, False)
            digits = ""
            while k < n:
                d = word_number(tokens[k])
                if d is None or d != int(d) or not 0 <= d <= 9:
                    break
                digits += str(int(d))
                k += 1
            if digits:
                return NumberMatch(value + float("0." + digits), i, k, False)
        m = _FRAC_RE.match(tokens[j])
        if m and value == int(value) and int(m.group(2)) and int(m.group(1)) < int(m.group(2)):
            return NumberMatch(value + int(m.group(1)) / int(m.group(2)), i, j + 1, False)
        if _DECIMAL_TAIL_RE.match(tokens[j]) and value == int(value):
            return NumberMatch(value + float(tokens[j]), i, j + 1, False)
    return NumberMatch(value, i, j, weak)


def read_digits(tokens: list[str], i: int, want: int = 10) -> tuple[str, int]:
    """Collect a phone number spoken as digit groups or single Hindi digits."""
    digits = ""
    j = i
    while j < len(tokens) and len(digits) < want + 2:
        t = tokens[j].lstrip("+")
        if t.isdigit():
            digits += t
        else:
            v = word_number(t)
            if v is not None and v == int(v) and 0 <= v <= 9 and not _NUM_RE.match(t):
                digits += str(int(v))
            elif t in ("double", "डबल") and j + 1 < len(tokens):
                v2 = word_number(tokens[j + 1])
                if v2 is None or not 0 <= v2 <= 9:
                    break
                digits += str(int(v2)) * 2
                j += 1
            else:
                break
        j += 1
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    return digits, j


# ---------------------------------------------------------------- speaking
_HI_WORD = {v: dev[0] for v, (dev, _lat) in HINDI_NUMBERS.items()}


def hindi_words(value: float) -> str:
    """14.5 -> 'साढ़े चौदह', 14.75 -> 'पौने पंद्रह', 1.5 -> 'डेढ़'."""
    whole = int(value)
    frac = round(value - whole, 2)
    if frac == 0 and whole in _HI_WORD:
        return _HI_WORD[whole]
    if value == 1.5:
        return "डेढ़"
    if value == 2.5:
        return "ढाई"
    if value == 0.5:
        return "आधा"
    if frac == 0.5 and whole in _HI_WORD:
        return f"साढ़े {_HI_WORD[whole]}"
    if frac == 0.25 and whole in _HI_WORD:
        return f"सवा {_HI_WORD[whole]}"
    if frac == 0.75 and (whole + 1) in _HI_WORD:
        return f"पौने {_HI_WORD[whole + 1]}"
    return format_value(value)


def english_words(value: float) -> str:
    whole = int(value)
    frac = round(value - whole, 2)
    tail = {0.25: " and a quarter", 0.5: " and a half", 0.75: " and three quarters"}.get(frac)
    if frac == 0:
        return str(whole)
    return f"{whole}{tail}" if tail else format_value(value)


def format_value(value: float) -> str:
    return str(int(value)) if value == int(value) else f"{value:g}"
