"""Devanagari -> Latin transliteration and a loose phonetic key.

The key lets "छाती", "chhati" and "chaati" meet as the same word, and lets a
customer saved as "प्रिया शर्मा" be found again when the browser hears "Priya".
"""

from __future__ import annotations

import re
import unicodedata

_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ii", "उ": "u", "ऊ": "uu", "ऋ": "ri", "ए": "e", "ऐ": "ai",
    "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e",
}
_MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "uu", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o",
    "ौ": "au", "ॉ": "o", "ॅ": "e",
}
_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh",
    "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d",
    "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r",
    "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
}
_NUKTA_FORMS = {"क": "q", "ख": "kh", "ग": "g", "ज": "z", "ड": "d", "ढ": "dh", "फ": "f", "य": "y"}
_PRECOMPOSED = {"क़": "क़", "ख़": "ख़", "ग़": "ग़", "ज़": "ज़", "ड़": "ड़", "ढ़": "ढ़", "फ़": "फ़", "य़": "य़"}
_VIRAMA, _NUKTA, _ANUSVARA, _CHANDRA, _VISARGA = "्", "़", "ं", "ँ", "ः"
_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_DEVANAGARI = re.compile(r"[ऀ-ॿ]")


def has_devanagari(text: str) -> bool:
    return bool(_DEVANAGARI.search(text))


def devanagari_digits(text: str) -> str:
    return text.translate(_DEV_DIGITS)


def transliterate(word: str) -> str:
    """Transliterate one Devanagari word to plain Latin (lowercase).

    Uses the common Hindi convention of dropping the inherent 'a' at the end
    of a word ("कमर" -> "kamar", not "kamara").
    """
    for src, dst in _PRECOMPOSED.items():
        word = word.replace(src, dst)
    out: list[str] = []
    chars = list(word)
    i = 0
    while i < len(chars):
        ch = chars[i]
        if ch in _CONSONANTS:
            base = _CONSONANTS[ch]
            if i + 1 < len(chars) and chars[i + 1] == _NUKTA:
                base = _NUKTA_FORMS.get(ch, base)
                i += 1
            nxt = chars[i + 1] if i + 1 < len(chars) else ""
            if nxt in _MATRAS:
                out.append(base + _MATRAS[nxt])
                i += 2
                continue
            if nxt == _VIRAMA:
                out.append(base)
                i += 2
                continue
            # inherent vowel, dropped at the end of the word
            rest = "".join(chars[i + 1 :])
            if not rest or all(c in (_ANUSVARA, _CHANDRA, _VISARGA) for c in rest):
                out.append(base + ("a" if rest else ""))
            else:
                out.append(base + "a")
            i += 1
            continue
        if ch in _VOWELS:
            out.append(_VOWELS[ch])
        elif ch in (_ANUSVARA, _CHANDRA):
            out.append("n")
        elif ch == _VISARGA:
            out.append("h")
        elif ch in _MATRAS:  # stray matra
            out.append(_MATRAS[ch])
        elif ch not in (_NUKTA, _VIRAMA):
            out.append(ch)
        i += 1
    return "".join(out)


def to_latin(text: str) -> str:
    """Transliterate every Devanagari word in `text`, leave other words as they are."""
    return " ".join(transliterate(w) if has_devanagari(w) else w for w in text.split())


def phonetic_key(word: str) -> str:
    """Spelling-insensitive key for Hindi/Hinglish words in either script."""
    w = unicodedata.normalize("NFC", word).lower()
    if has_devanagari(w):
        w = transliterate(w)
    w = re.sub(r"[^a-z0-9.]", "", w)
    for a, b in (("chh", "c"), ("ch", "c"), ("sh", "s"), ("ph", "f"), ("w", "v"), ("z", "j"), ("q", "k"),
                 ("x", "ks"), ("ee", "i"), ("oo", "u")):
        w = w.replace(a, b)
    w = re.sub(r"([bdgjkt])h", r"\1", w)
    w = w.replace("aa", "a").replace("ii", "i").replace("uu", "u")
    w = re.sub(r"(.)\1+", r"\1", w)
    w = re.sub(r"(?<=[aeiou])h$", "", w)
    w = re.sub(r"m(?=[bpvf])", "n", w)
    return w


def display_name(raw: str) -> str:
    """'प्रिया शर्मा' -> 'Priya Sharma'; 'priya sharma' -> 'Priya Sharma'."""
    words = []
    for w in raw.split():
        latin = transliterate(w) if has_devanagari(w) else w
        latin = re.sub(r"aa$", "a", latin)
        latin = latin.replace("ii", "ee").replace("uu", "oo")
        words.append(latin[:1].upper() + latin[1:].lower() if latin else latin)
    return " ".join(words)


def speakable_latin(text: str) -> str:
    """Romanised reply for devices with no Hindi voice ("कमर बत्तीस" -> "kamar battees")."""
    out = []
    for w in text.split():
        core = w.strip(".,?!।:")
        tail = w[len(core.rstrip()):] if core else w
        if has_devanagari(core):
            latin = transliterate(core)
            latin = re.sub(r"aa$", "a", latin).replace("ii", "ee").replace("uu", "oo")
            out.append(latin + w[len(core):])
        else:
            out.append(w)
    return " ".join(out)


def name_key(name: str) -> str:
    return " ".join(phonetic_key(w) for w in name.split() if w)


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a or not b:
        return len(a) or len(b)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def name_similarity(a: str, b: str) -> float:
    """0..1 similarity between two customer names in any script."""
    ka, kb = name_key(a).split(), name_key(b).split()
    if not ka or not kb:
        return 0.0
    # best alignment of each word of the shorter name
    short, long_ = (ka, kb) if len(ka) <= len(kb) else (kb, ka)
    total = 0.0
    for w in short:
        best = 0.0
        for v in long_:
            d = levenshtein(w, v)
            best = max(best, 1 - d / max(len(w), len(v), 1))
        total += best
    score = total / len(short)
    # a one-word query ("Priya") matching a two-word name is slightly less certain
    if len(short) < len(long_):
        score *= 0.92
    return round(score, 3)
