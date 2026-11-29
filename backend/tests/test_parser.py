"""The Hinglish measurement engine: numbers, fields, corrections, commands."""

from datetime import date

import pytest

from app.nlu.numbers import hindi_words, read_digits, read_number
from app.nlu.parser import Context, parse
from app.nlu.translit import name_similarity, phonetic_key

TODAY = date(2026, 11, 29)  # a Sunday


def values(text, **kw):
    r = parse(text, Context(today=TODAY, **kw))
    return {a.field: a.value for a in r.actions if a.type == "set_measurement"}


def actions(text, **kw):
    return [a.type for a in parse(text, Context(today=TODAY, **kw)).actions]


@pytest.mark.parametrize("spoken, expected", [
    ("saadhe chaudah", 14.5), ("साढ़े 14", 14.5), ("साढे चौदह", 14.5), ("paune pandrah", 14.75),
    ("पौने पंद्रह", 14.75), ("sawa 15", 15.25), ("सवा सोलह", 16.25), ("dedh", 1.5), ("ढाई", 2.5),
    ("14.5", 14.5), ("14 point 5", 14.5), ("14 पॉइंट 5", 14.5), ("14 1/2", 14.5), ("14 aur aadha", 14.5),
    ("14 और आधा", 14.5), ("fourteen and a half", 14.5), ("thirty six", 36), ("छत्तीस", 36), ("chhattees", 36),
    ("36 and three quarters", 36.75), ("dedh sau", 150), ("saadhe teen sau", 350), ("aath sau pachaas", 850),
    ("ek hazaar do sau", 1200), ("baarah sau", 1200), ("paune do sau", 175),
])
def test_numbers_the_indian_way(spoken, expected):
    m = read_number(spoken.lower().split(), 0)
    assert m is not None and m.value == pytest.approx(expected)


def test_hindi_readback_words():
    assert hindi_words(14.5) == "साढ़े चौदह"
    assert hindi_words(14.75) == "पौने पंद्रह"
    assert hindi_words(15.25) == "सवा पंद्रह"
    assert hindi_words(36) == "छत्तीस"


def test_phone_numbers():
    assert read_digits("98765 43210".split(), 0)[0] == "9876543210"
    assert read_digits("+91 98765 43210".split(), 0)[0] == "9876543210"
    assert read_digits("नौ आठ सात छह पांच चार तीन दो एक शून्य".split(), 0)[0] == "9876543210"


def test_full_blouse_dictation_latin():
    v = values("lambai saadhe chaudah chhati chhattees kamar battees kandha paune pandrah")
    assert v == {"length": 14.5, "chest": 36, "waist": 32, "shoulder": 14.75}


def test_full_blouse_dictation_devanagari():
    v = values("लंबाई साढ़े 14 छाती 36 कमर 32 कंधा पौने 15")
    assert v == {"length": 14.5, "chest": 36, "waist": 32, "shoulder": 14.75}


def test_compound_fields_neck_and_sleeve():
    assert values("gala aage saat peeche nau") == {"front_neck": 7, "back_neck": 9}
    assert values("आगे का गला 7 पीछे का गला 9") == {"front_neck": 7, "back_neck": 9}
    assert values("baanh lambai 10 gola 12") == {"sleeve_length": 10, "sleeve_round": 12}
    assert values("बांह की लंबाई 10") == {"sleeve_length": 10}
    assert values("upper chest 34") == {"upper_chest": 34}


def test_english_dictation():
    assert values("waist thirty two and a half, shoulder fourteen") == {"waist": 32.5, "shoulder": 14}


def test_bare_numbers_follow_the_checklist():
    assert values("14.5") == {"length": 14.5}
    assert values("36", values={"length": 14.5}) == {"chest": 36}
    assert values("14.5 36") == {"length": 14.5, "chest": 36}


def test_bare_number_goes_to_the_field_on_screen():
    # the tailor tapped "Waist" (or said "kamar dobara"), then just says the number
    assert values("31", values={"length": 14.5}, expected="waist") == {"waist": 31}
    assert values("31 15", values={"length": 14.5}, expected="waist") == {"waist": 31, "chest": 15}


def test_correction_replaces_last_field():
    v = values("nahi 34", values={"waist": 32}, last_field="waist")
    assert v == {"waist": 34}
    # within one sentence, the corrected value wins
    assert values("kamar 32 nahi nahi 34") == {"waist": 34}


def test_reject_and_confirm():
    assert actions("नहीं", awaiting="waist") == ["reject"]
    assert actions("haan") == ["confirm"]
    assert actions("galat hai") == ["reject"]


def test_commands():
    assert actions("padh ke sunao") == ["readback"]
    assert actions("save karo") == ["save"]
    assert actions("pichla hatao") == ["undo"]
    assert actions("ruko") == ["pause"]


def test_weak_words_are_not_measurements():
    assert values("kar do") == {}
    assert values("ek customer aayi hai") == {}


def test_mohri_maps_to_the_garment():
    assert values("mohri 9", garment="salwar") == {"bottom": 9}
    assert values("mohri 9", garment="blouse") == {"sleeve_round": 9}


def test_centimetres_are_converted():
    r = parse("chest 92 cm", Context(today=TODAY))
    a = r.actions[0]
    assert a.value == pytest.approx(36.25)
    assert any(f["code"] == "converted" for f in a.flags)


def test_out_of_range_flag_and_suggestion():
    r = parse("chhati 360", Context(today=TODAY))
    flag = next(f for f in r.actions[0].flags if f["code"] == "range")
    assert flag["suggestion"] == 36
    assert "36" in r.reply or "छत्तीस" in r.reply


def test_history_flag_against_last_fitting():
    r = parse("kamar 23", Context(today=TODAY, previous={"waist": (32.0, "2026-03-12")}))
    a = r.actions[0]
    assert any(f["code"] == "history" for f in a.flags)
    assert a.data.get("needs_confirmation")
    assert "बत्तीस" in r.reply


def test_customer_and_garment():
    r = parse("Priya ji ka blouse", Context(today=TODAY))
    assert [(a.type, a.text) for a in r.actions] == [("set_customer", "Priya"), ("set_garment", "blouse")]
    r = parse("nayi customer Sunita Devi, phone 98765 43210", Context(today=TODAY))
    kinds = {a.type: a for a in r.actions}
    assert kinds["set_customer"].text == "Sunita Devi"
    assert kinds["set_customer"].data["is_new"] is True
    assert kinds["set_phone"].text == "9876543210"


def test_devanagari_customer_name_is_kept_and_romanised():
    r = parse("प्रिया शर्मा की कुर्ती", Context(today=TODAY))
    c = next(a for a in r.actions if a.type == "set_customer")
    assert c.text == "Priya Sharma"
    assert c.data["spoken"] == "प्रिया शर्मा"


def test_delivery_price_advance():
    r = parse("delivery 15 tareekh, daam 650, 200 advance diye", Context(today=TODAY))
    got = {a.type: (a.text or a.value) for a in r.actions}
    assert got == {"set_delivery": "2026-12-15", "set_price": 650, "set_advance": 200}


@pytest.mark.parametrize("spoken, iso", [
    ("parson tak chahiye", "2026-12-01"), ("delivery kal", "2026-11-30"), ("delivery 5 din mein", "2026-12-04"),
    ("delivery agle shanivaar", "2026-12-05"), ("delivery 20 december", "2026-12-20"),
    ("डिलीवरी 3 तारीख", "2026-12-03"),
])
def test_delivery_phrases(spoken, iso):
    r = parse(spoken, Context(today=TODAY))
    assert [a.text for a in r.actions if a.type == "set_delivery"] == [iso]


def test_measurement_is_never_read_as_a_date():
    assert values("kamar 30 din") == {"waist": 30}


def test_notes_keep_their_words():
    r = parse("note gala deep rakhna, peeche dori aur lining", Context(today=TODAY))
    assert r.actions[0].type == "add_note"
    assert r.actions[0].text == "gala deep rakhna, peeche dori aur lining"


def test_readback_lists_taken_and_missing():
    r = parse("padh ke sunao", Context(today=TODAY, values={"length": 14.5, "chest": 36}))
    assert r.reply.startswith("लंबाई साढ़े चौदह, छाती छत्तीस")
    assert "बाकी" in r.reply


def test_english_replies():
    r = parse("kamar 23", Context(today=TODAY, language="en", previous={"waist": (32.0, "2026-03-12")}))
    assert "Last time it was 32" in r.reply


def test_cross_script_names():
    assert phonetic_key("छाती") == phonetic_key("chhati") == phonetic_key("chaati")
    assert name_similarity("प्रिया शर्मा", "Priya Sharma") == 1.0
    assert name_similarity("Sunita", "Sangita") < 0.85


def test_unknown_speech_is_reported_not_guessed():
    r = parse("aaj mausam accha hai", Context(today=TODAY))
    assert not [a for a in r.actions if a.type == "set_measurement"]
    assert r.unparsed
