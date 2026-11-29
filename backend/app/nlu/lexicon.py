"""Vocabulary of an Indian tailoring shop, in Devanagari and Latin script.

Everything the parser understands lives here as data, so adding a language or
a garment is an edit to this file, not to the parser.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# --------------------------------------------------------------------------
# Numbers. Hindi numerals 1-99 are irregular, so they are listed in full.
# Each entry: value -> (Devanagari forms, Latin spellings)
# --------------------------------------------------------------------------
HINDI_NUMBERS: dict[int, tuple[tuple[str, ...], tuple[str, ...]]] = {
    0: (("शून्य", "जीरो", "ज़ीरो"), ("shunya", "zero")),
    1: (("एक",), ("ek", "aek")),
    2: (("दो",), ("do", "doh")),
    3: (("तीन",), ("teen", "tin", "tiin")),
    4: (("चार",), ("char", "chaar", "chaar")),
    5: (("पांच", "पाँच", "पाच"), ("paanch", "panch", "paach", "panch")),
    6: (("छह", "छः", "छे", "छै", "छ"), ("chhah", "chhe", "chhai", "chah", "che", "cheh", "chhah")),
    7: (("सात",), ("saat", "sat")),
    8: (("आठ",), ("aath", "aat", "ath")),
    9: (("नौ",), ("nau", "nao")),
    10: (("दस",), ("das", "dus", "dass")),
    11: (("ग्यारह", "ग्यारा"), ("gyarah", "gyaarah", "gyara", "gyaara", "giyara")),
    12: (("बारह", "बारा"), ("barah", "baarah", "bara", "baara")),
    13: (("तेरह", "तेरा"), ("terah", "tera", "terha")),
    14: (("चौदह", "चौदा"), ("chaudah", "chaudha", "chauda", "chodah", "choda", "chaudaa")),
    15: (("पंद्रह", "पन्द्रह", "पंद्रा"), ("pandrah", "pandra", "pandhra", "pandara", "pandhrah")),
    16: (("सोलह", "सोला"), ("solah", "sola", "solaa")),
    17: (("सत्रह", "सतरह", "सत्रा"), ("satrah", "satra", "sattrah", "satara")),
    18: (("अठारह", "अठारा"), ("atharah", "athara", "attharah", "athaara", "atharaa")),
    19: (("उन्नीस",), ("unnis", "unnees", "unis", "unees")),
    20: (("बीस",), ("bees", "bis", "biis")),
    21: (("इक्कीस",), ("ikkis", "ikkees", "ikis")),
    22: (("बाईस",), ("baais", "bais", "baaees", "baees")),
    23: (("तेईस",), ("teis", "teees", "teyis")),
    24: (("चौबीस",), ("chaubis", "chaubees", "chobis", "chaubiis")),
    25: (("पच्चीस",), ("pachchis", "pachis", "pacchis", "pachees", "pachchees")),
    26: (("छब्बीस",), ("chhabbis", "chabbis", "chhabbees", "chabees")),
    27: (("सत्ताईस",), ("sattais", "sataais", "sattaees", "satais")),
    28: (("अट्ठाईस", "अठाईस"), ("atthais", "athais", "athaais", "atthaees", "athaees")),
    29: (("उनतीस", "उन्तीस"), ("untis", "untees", "unatis")),
    30: (("तीस",), ("tees", "tis", "thees")),
    31: (("इकतीस", "इकत्तीस"), ("iktis", "iktees", "ikattis")),
    32: (("बत्तीस",), ("battis", "battees", "batis", "batees")),
    33: (("तैंतीस", "तेतीस"), ("taintis", "tentis", "taintees", "tetis", "tetees")),
    34: (("चौंतीस", "चौतीस"), ("chautis", "chauntis", "chontis", "chautees", "chauntees")),
    35: (("पैंतीस", "पैतीस"), ("paintis", "paintees", "pentis", "pentees")),
    36: (("छत्तीस",), ("chhattis", "chattis", "chhattees", "chattees", "chhatis")),
    37: (("सैंतीस", "सैतीस"), ("saintis", "saintees", "sentis", "sentees")),
    38: (("अड़तीस", "अडतीस", "अरतीस"), ("adtis", "adtees", "artis", "artees", "adhtis")),
    39: (("उनतालीस", "उन्तालीस"), ("untalis", "untaalis", "untalees", "untaalees")),
    40: (("चालीस",), ("chalis", "chaalis", "chalees", "chaalees")),
    41: (("इकतालीस",), ("iktalis", "iktaalis", "iktalees")),
    42: (("बयालीस", "बियालीस"), ("bayalis", "bayaalis", "biyalis", "bayalees")),
    43: (("तैंतालीस", "तेतालीस"), ("taintalis", "taintaalis", "tetalis", "taintalees")),
    44: (("चौवालीस", "चवालीस"), ("chauvalis", "chavalis", "chauwalis", "chavaalis", "chauvalees")),
    45: (("पैंतालीस", "पैतालीस"), ("paintalis", "paintaalis", "pentalis", "paintalees")),
    46: (("छियालीस", "छियालिस"), ("chhiyalis", "chiyalis", "chhiyaalis", "chiyaalees")),
    47: (("सैंतालीस", "सैतालीस"), ("saintalis", "saintaalis", "sentalis", "saintalees")),
    48: (("अड़तालीस", "अडतालीस"), ("adtalis", "adtaalis", "artalis", "adtalees")),
    49: (("उनचास", "उन्चास"), ("unchas", "unchaas", "unchaans")),
    50: (("पचास",), ("pachas", "pachaas", "pachaas")),
    51: (("इक्यावन",), ("ikyavan", "ikyaavan", "ikyawan")),
    52: (("बावन",), ("bavan", "baavan", "bawan")),
    53: (("तिरपन",), ("tirpan", "tirepan")),
    54: (("चौवन",), ("chauvan", "chauwan", "chovan")),
    55: (("पचपन",), ("pachpan",)),
    56: (("छप्पन",), ("chhappan", "chappan")),
    57: (("सत्तावन",), ("sattavan", "sattaavan", "sattawan")),
    58: (("अट्ठावन",), ("atthavan", "athavan", "atthaavan")),
    59: (("उनसठ",), ("unsath", "unsaath")),
    60: (("साठ",), ("saath", "sath")),
    61: (("इकसठ",), ("iksath",)),
    62: (("बासठ",), ("basath", "baasath")),
    63: (("तिरसठ",), ("tirsath",)),
    64: (("चौंसठ", "चौसठ"), ("chaunsath", "chausath")),
    65: (("पैंसठ", "पैसठ"), ("painsath", "pensath")),
    66: (("छियासठ",), ("chhiyasath", "chiyasath")),
    67: (("सड़सठ", "सडसठ"), ("sadsath", "sarsath")),
    68: (("अड़सठ", "अडसठ"), ("adsath", "arsath")),
    69: (("उनहत्तर",), ("unhattar",)),
    70: (("सत्तर",), ("sattar", "satar")),
    71: (("इकहत्तर",), ("ikhattar",)),
    72: (("बहत्तर",), ("bahattar",)),
    73: (("तिहत्तर",), ("tihattar",)),
    74: (("चौहत्तर",), ("chauhattar",)),
    75: (("पचहत्तर",), ("pachhattar", "pachattar")),
    76: (("छिहत्तर",), ("chhihattar", "chihattar")),
    77: (("सतहत्तर",), ("sathattar", "satattar")),
    78: (("अठहत्तर",), ("athhattar", "athattar")),
    79: (("उन्यासी", "उनासी"), ("unyasi", "unasi")),
    80: (("अस्सी",), ("assi", "asi")),
    81: (("इक्यासी",), ("ikyasi",)),
    82: (("बयासी",), ("bayasi",)),
    83: (("तिरासी",), ("tirasi",)),
    84: (("चौरासी",), ("chaurasi",)),
    85: (("पचासी",), ("pachasi",)),
    86: (("छियासी",), ("chhiyasi", "chiyasi")),
    87: (("सत्तासी",), ("sattasi",)),
    88: (("अट्ठासी",), ("atthasi", "athasi")),
    89: (("नवासी",), ("navasi",)),
    90: (("नब्बे",), ("nabbe", "nabbey")),
    91: (("इक्यानवे",), ("ikyanve",)),
    92: (("बानवे",), ("banve", "baanve")),
    93: (("तिरानवे",), ("tiranve",)),
    94: (("चौरानवे",), ("chauranve",)),
    95: (("पचानवे",), ("pachanve",)),
    96: (("छियानवे",), ("chhiyanve",)),
    97: (("सत्तानवे",), ("sattanve",)),
    98: (("अट्ठानवे",), ("atthanve",)),
    99: (("निन्यानवे",), ("ninyanve",)),
}

ENGLISH_NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fourty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
ENGLISH_TENS = {20, 30, 40, 50, 60, 70, 80, 90}

# Multipliers (sau = hundred, hazaar = thousand)
MULTIPLIERS = {
    100: (("सौ",), ("sau", "hundred")),
    1000: (("हज़ार", "हजार"), ("hazaar", "hazar", "hajar", "hajaar", "thousand")),
    100000: (("लाख",), ("lakh", "lac", "lakhs")),
}

# Fraction words, the way Indian tailors actually say measurements.
#   prefix  : modifies the number that follows   (saadhe 14 = 14.5)
#   value   : stands alone                       (dedh = 1.5)
#   suffix  : added to the number before it      (14 aur aadha = 14.5)
FRACTION_PREFIX = {
    0.5: (("साढ़े", "साढे", "साड़े", "साडे"), ("saadhe", "sadhe", "saade", "sade", "saadey", "sadhey", "saarhe", "sarhe")),
    0.25: (("सवा",), ("sawa", "sava", "savva", "sawwa")),
    -0.25: (("पौने", "पोने"), ("paune", "pone", "poune", "pawne", "paune")),
}
FRACTION_VALUE = {
    1.5: (("डेढ़", "डेढ", "डेड़", "डेड"), ("dedh", "derh", "ded", "dedd", "dhedh")),
    2.5: (("ढाई",), ("dhai", "dhaai", "dhaee", "dhayi", "dhaii")),
    0.5: (("आधा", "आधी", "आधे"), ("aadha", "adha", "aadhi", "adhi", "aadhe", "half")),
    0.75: (("पौना", "पौन"), ("pauna", "pona", "paun")),
    0.25: (("चौथाई",), ("chauthai", "quarter")),
}
AND_WORDS = (("और", "व", "एंड"), ("aur", "or", "and", "n", "&"))
POINT_WORDS = (("पॉइंट", "प्वाइंट", "दशमलव", "पोइंट"), ("point", "dot", "pt", "dashamlav"))

UNIT_WORDS = {
    "in": (("इंच", "इन्च"), ("inch", "inches", "inchi", "in", "\"")),
    "cm": (("सेंटीमीटर", "सेमी", "सीएम", "सेंटी"), ("cm", "cms", "centimeter", "centimetre", "centimeters", "centi")),
}
CURRENCY_WORDS = (("रुपये", "रुपए", "रुपया", "रूपए", "रूपये", "₹", "रु"), ("rupaye", "rupay", "rupees", "rupee", "rs", "rupiya", "rupaiya", "inr", "₹"))

# --------------------------------------------------------------------------
# Measurement fields. `base` words can take a qualifier ("baanh lambai").
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class FieldDef:
    key: str
    en: str
    hi: str
    aliases: tuple[str, ...]


FIELDS: dict[str, FieldDef] = {f.key: f for f in [
    FieldDef("length", "Length", "लंबाई", ("length", "lambai", "lambaai", "lambayi", "lambae", "लंबाई", "लम्बाई",
                                         "लेंथ", "full length", "kul lambai", "कुल लंबाई", "total length")),
    FieldDef("chest", "Chest / Bust", "छाती", ("chest", "bust", "chhati", "chati", "chhaati", "chaati", "seena",
                                             "sina", "छाती", "सीना", "चेस्ट", "बस्ट", "chest round")),
    FieldDef("upper_chest", "Upper chest", "ऊपरी छाती", ("upper chest", "upar chhati", "upar ki chhati", "upari chhati",
                                                       "ऊपर छाती", "ऊपर की छाती", "ऊपरी छाती", "अपर चेस्ट")),
    FieldDef("waist", "Waist", "कमर", ("waist", "kamar", "kamr", "कमर", "वेस्ट", "waist round")),
    FieldDef("stomach", "Stomach", "पेट", ("stomach", "pet", "tummy", "पेट", "स्टमक", "belly")),
    FieldDef("hip", "Hip / Seat", "हिप", ("hip", "hips", "seat", "kulha", "kulhe", "हिप", "हिप्स", "सीट", "कूल्हा", "कूल्हे")),
    FieldDef("shoulder", "Shoulder", "कंधा", ("shoulder", "shoulders", "kandha", "kandhe", "kanda", "teera", "tira",
                                            "कंधा", "कंधे", "कन्धा", "शोल्डर", "तीरा")),
    FieldDef("sleeve_length", "Sleeve length", "बांह लंबाई", ("sleeve length", "sleeve", "sleeves", "baanh", "bah", "baah",
                                                             "banh", "bahu", "aasteen", "aastin", "astin", "बांह", "बाँह",
                                                             "बाह", "बाजू", "आस्तीन", "स्लीव", "स्लीव लेंथ", "स्लीव्स",
                                                             "baju", "sleeve lambai")),
    FieldDef("sleeve_round", "Sleeve round", "बांह गोलाई", ("sleeve round", "bicep", "biceps", "baanh gola", "बाइसेप",
                                                           "बाइसेप्स", "बांह गोलाई", "बांह गोला", "sleeve gola")),
    FieldDef("sleeve_opening", "Sleeve opening", "बांह मोहरी", ("sleeve opening", "sleeve mohri", "baanh mohri", "बांह मोहरी")),
    FieldDef("armhole", "Armhole", "आर्महोल", ("armhole", "arm hole", "armholes", "आर्महोल", "आर्म होल", "bagal", "बगल",
                                             "mudha", "मुड्ढा", "मुढ़ा")),
    FieldDef("front_neck", "Front neck", "आगे गला", ("front neck", "neck front", "front gala", "gala aage", "aage gala",
                                                    "aage ka gala", "गला आगे", "आगे का गला", "आगे गला", "फ्रंट नेक")),
    FieldDef("back_neck", "Back neck", "पीछे गला", ("back neck", "neck back", "back gala", "gala peeche", "peeche gala",
                                                   "peeche ka gala", "गला पीछे", "पीछे का गला", "पीछे गला", "बैक नेक")),
    FieldDef("collar", "Collar / Neck", "कॉलर", ("collar", "collar size", "कॉलर", "कालर", "neck round", "gala gol")),
    FieldDef("apex", "Apex point", "पॉइंट", ("apex", "apex point", "dart point", "पॉइंट", "एपेक्स", "शोल्डर टू एपेक्स")),
    FieldDef("slit", "Slit", "चाक", ("slit", "chaak", "chak", "चाक", "स्लिट", "kat")),
    FieldDef("thigh", "Thigh", "जांघ", ("thigh", "thighs", "jangh", "jaangh", "जांघ", "जाँघ", "थाई")),
    FieldDef("knee", "Knee", "घुटना", ("knee", "ghutna", "ghutne", "घुटना", "घुटने", "नी")),
    FieldDef("bottom", "Bottom / Mohri", "मोहरी", ("bottom", "mohri", "mohari", "moori", "paincha", "मोहरी", "मुहरी",
                                                 "बॉटम", "पायंचा", "ankle")),
    FieldDef("cuff", "Cuff", "कफ", ("cuff", "cuffs", "कफ")),
]}

# Base nouns that pick a field together with a qualifier.
BASE_WORDS = {
    "sleeve": ("sleeve", "sleeves", "baanh", "bah", "baah", "banh", "bahu", "baju", "aasteen", "aastin", "astin",
               "बांह", "बाँह", "बाह", "बाजू", "आस्तीन", "स्लीव", "स्लीव्स"),
    "neck": ("gala", "galaa", "neck", "गला", "गले", "नेक"),
    "chest": ("chhati", "chati", "chest", "छाती", "चेस्ट"),
}
QUALIFIER_WORDS = {
    "length": ("lambai", "lambaai", "length", "लंबाई", "लम्बाई", "लेंथ"),
    "round": ("gola", "golai", "golaai", "round", "ghera", "goli", "गोला", "गोलाई", "घेरा", "राउंड", "moti", "मोटाई"),
    "front": ("aage", "age", "front", "samne", "saamne", "आगे", "सामने", "फ्रंट"),
    "back": ("peeche", "piche", "pichhe", "back", "पीछे", "पिछला", "बैक"),
    "upper": ("upar", "upari", "upper", "ऊपर", "ऊपरी", "अपर"),
    "opening": ("mohri", "mohari", "opening", "मोहरी"),
}
# (base, qualifier) -> field
COMPOUNDS = {
    ("sleeve", "length"): "sleeve_length",
    ("sleeve", "round"): "sleeve_round",
    ("sleeve", "opening"): "sleeve_opening",
    ("neck", "front"): "front_neck",
    ("neck", "back"): "back_neck",
    ("neck", "round"): "collar",
    ("chest", "upper"): "upper_chest",
}

# --------------------------------------------------------------------------
# Garments: the ordered checklist a tailor follows, with plausible adult
# ranges in inches. Out-of-range values are flagged, never blocked.
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class GarmentDef:
    key: str
    en: str
    hi: str
    aliases: tuple[str, ...]
    fields: tuple[tuple[str, float, float], ...]  # (field, min, max)
    default_neck: str = "front_neck"
    mohri_field: str = "bottom"

    @property
    def order(self) -> list[str]:
        return [f for f, _, _ in self.fields]

    def range_of(self, field_key: str) -> tuple[float, float] | None:
        for f, lo, hi in self.fields:
            if f == field_key:
                return lo, hi
        return None


GARMENTS: dict[str, GarmentDef] = {g.key: g for g in [
    GarmentDef("blouse", "Saree blouse", "ब्लाउज", ("blouse", "blause", "blouj", "choli", "ब्लाउज", "ब्लाउज़", "चोली"),
               (("length", 11, 20), ("chest", 26, 56), ("upper_chest", 25, 54), ("waist", 22, 52),
                ("shoulder", 11, 18), ("sleeve_length", 3, 24), ("sleeve_round", 8, 20), ("armhole", 12, 24),
                ("front_neck", 3, 12), ("back_neck", 3, 14), ("apex", 7, 13)),
               mohri_field="sleeve_round"),
    GarmentDef("kurti", "Kurti / Kurta", "कुर्ती", ("kurti", "kurta", "kurtee", "suit", "kameez", "कुर्ती", "कुर्ता", "सूट", "कमीज"),
               (("length", 26, 52), ("chest", 26, 56), ("waist", 22, 52), ("hip", 30, 62), ("shoulder", 11, 20),
                ("sleeve_length", 3, 26), ("sleeve_round", 6, 20), ("armhole", 12, 26), ("front_neck", 3, 12),
                ("back_neck", 3, 14), ("slit", 6, 24)),
               mohri_field="sleeve_round"),
    GarmentDef("salwar", "Salwar / Churidar", "सलवार", ("salwar", "salvar", "shalwar", "churidar", "pajama", "pyjama",
                                                      "palazzo", "plazo", "सलवार", "चूड़ीदार", "पजामा", "पायजामा", "प्लाज़ो"),
               (("length", 30, 48), ("waist", 22, 52), ("hip", 30, 62), ("thigh", 16, 36), ("knee", 12, 28),
                ("bottom", 5, 30))),
    GarmentDef("pant", "Pant / Trouser", "पैंट", ("pant", "pants", "trouser", "trousers", "patloon", "पैंट", "पतलून", "ट्राउजर"),
               (("length", 30, 46), ("waist", 24, 52), ("hip", 30, 58), ("thigh", 18, 36), ("knee", 13, 28),
                ("bottom", 11, 24))),
    GarmentDef("shirt", "Shirt", "शर्ट", ("shirt", "shirts", "kameej", "शर्ट", "कमीज़"),
               (("length", 24, 36), ("chest", 30, 58), ("stomach", 26, 58), ("hip", 30, 58), ("shoulder", 14, 22),
                ("sleeve_length", 7, 28), ("cuff", 7, 13), ("collar", 12, 20)),
               default_neck="collar", mohri_field="cuff"),
]}

# --------------------------------------------------------------------------
# Commands and keywords
# --------------------------------------------------------------------------
COMMANDS: dict[str, tuple[str, ...]] = {
    "undo": ("undo", "pichla hatao", "pichhla hatao", "last wala hatao", "last hatao", "hatao", "hata do", "mita do",
             "mitao", "cancel last", "delete last", "remove last", "पिछला हटाओ", "हटाओ", "हटा दो", "मिटाओ", "मिटा दो"),
    "readback": ("padho", "padh ke sunao", "padhke sunao", "sunao", "read back", "read out", "read all", "repeat",
                 "dohrao", "sab batao", "check karo", "पढ़ो", "पढ़कर सुनाओ", "पढ़ के सुनाओ", "सुनाओ", "दोहराओ",
                 "सब बताओ", "रीड बैक"),
    "save": ("save", "save karo", "save kar do", "ho gaya", "ho gya", "done", "finish", "khatam", "pakka karo",
             "order banao", "order save", "सेव", "सेव करो", "सेव कर दो", "हो गया", "खत्म", "ख़त्म", "पक्का करो",
             "ऑर्डर बनाओ"),
    "confirm": ("haan", "haa", "han", "ha", "haanji", "haan ji", "yes", "yeah", "yep", "sahi hai", "sahi", "theek hai",
                "thik hai", "theek", "ok", "okay", "confirm", "correct", "bilkul", "हाँ", "हां", "हा", "हाँ जी", "हां जी",
                "सही है", "सही", "ठीक है", "ठीक", "ओके", "बिल्कुल", "कन्फर्म"),
    "reject": ("nahi", "nahin", "nai", "na", "no", "mat karo", "rehne do", "नहीं", "नही", "ना", "मत करो", "रहने दो"),
    "skip": ("skip", "chhodo", "chodo", "agla", "next", "baad mein", "baad me", "छोड़ो", "छोडो", "अगला", "स्किप",
             "बाद में"),
    "pause": ("ruko", "ruk jao", "band karo", "stop", "stop listening", "pause", "रुको", "रुक जाओ", "बंद करो", "स्टॉप"),
    "new_order": ("naya order", "new order", "nayi customer", "naya customer", "new customer", "नया ऑर्डर",
                  "नई कस्टमर", "नया कस्टमर", "नया ग्राहक", "नई ग्राहक"),
}

CORRECTION_WORDS = ("nahi", "nahin", "nai", "galat", "galti", "wrong", "sorry", "actually", "matlab", "i mean",
                    "नहीं", "नही", "गलत", "ग़लत", "गलती", "सॉरी", "मतलब")

CUSTOMER_WORDS = ("naam", "name", "customer", "grahak", "grahk", "client", "नाम", "कस्टमर", "ग्राहक", "क्लाइंट")
NEW_WORDS = ("nayi", "naya", "nai", "new", "नई", "नया", "नयी")
HONORIFICS = ("ji", "jee", "जी", "madam", "मैडम", "mam", "sir", "सर", "sahab", "साहब")
POSSESSIVE = ("ka", "ki", "ke", "का", "की", "के")
PHONE_WORDS = ("phone", "mobile", "number", "nambar", "contact", "फोन", "फ़ोन", "मोबाइल", "नंबर", "नम्बर")
DELIVERY_WORDS = ("delivery", "deliver", "dena", "deni", "dene", "dedo", "chahiye", "ready", "taiyar", "taiyaar", "due",
                  "डिलीवरी", "देना", "देनी", "चाहिए", "तैयार", "रेडी", "trial", "ट्रायल")
PRICE_WORDS = ("daam", "dam", "price", "rate", "silai", "silaai", "stitching", "charge", "charges", "kimat", "keemat",
               "total", "fees", "दाम", "कीमत", "सिलाई", "चार्ज", "प्राइस", "रेट", "टोटल")
ADVANCE_WORDS = ("advance", "adwance", "agrim", "jama", "एडवांस", "एडवान्स", "अग्रिम", "जमा")
NOTE_WORDS = ("note", "notes", "likho", "likh lo", "design", "style", "instruction", "नोट", "लिखो", "लिख लो",
              "डिजाइन", "डिज़ाइन", "स्टाइल")
STYLE_HINTS = ("lining", "piping", "hook", "hooks", "zip", "dori", "padding", "pad", "cup", "katori", "princess",
               "boat neck", "deep", "collar", "button", "बटन", "लाइनिंग", "पाइपिंग", "हुक", "ज़िप", "जिप", "डोरी", "पैडिंग",
               "कटोरी", "डीप", "fabric", "kapda", "कपड़ा", "colour", "color", "रंग", "embroidery", "कढ़ाई", "lace", "लेस")
FILLER_WORDS = ("hai", "he", "h", "है", "हैं", "ko", "को", "se", "से", "me", "mein", "में", "ka", "ki", "ke", "का",
                "की", "के", "to", "तो", "bhi", "भी", "wala", "wali", "वाला", "वाली", "please", "plz", "कृपया", "ab",
                "अब", "aur", "और", "and", "the", "is", "of", "ye", "yeh", "यह", "ये", "toh", "the", "a", "an", "uska",
                "उसका", "uski", "उसकी", "kar", "karo", "करो", "kardo", "कर", "do", "दो", "lo", "लो", "likha", "लिखा",
                "measurement", "naap", "नाप", "माप", "maap", "diye", "diya", "liye", "liya", "mile", "mila", "दिए", "दिया",
                "लिए", "लिया", "मिले", "मिला", "rakho", "रखो", "rakhna", "रखना", "hoga", "होगा", "hogi", "होगी",
                "chahie", "jo", "जो", "ji", "जी", "abhi", "अभी", "phir", "फिर", "dobara", "दोबारा", "se", "tak", "तक")
