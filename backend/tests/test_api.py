"""HTTP API: the full fitting -> order flow, validation, voice questions."""


def test_health_and_meta(client):
    assert client.get("/api/health").json()["status"] == "ok"
    meta = client.get("/api/meta").json()
    keys = [g["key"] for g in meta["garments"]]
    assert keys == ["blouse", "kurti", "salwar", "pant", "shirt"]
    blouse = meta["garments"][0]
    assert len(blouse["fields"]) >= 8  # a saree blouse needs eight or more measurements
    # with no keys the app says exactly what it is using
    assert meta["providers"]["stt"]["id"] == "browser-stt"
    assert meta["providers"]["llm"]["id"] == "rules"
    assert meta["providers"]["tts"]["id"] == "browser-tts"


def test_demo_shop_is_seeded(client):
    summary = client.get("/api/summary").json()
    assert summary["customers"] >= 6
    assert summary["due_today"] >= 1 and summary["overdue"] >= 1


def test_parse_matches_saved_customer_across_scripts(client):
    r = client.post("/api/parse", json={"text": "सुनीता जी का ब्लाउज", "garment": "kurti"}).json()
    cust = next(a for a in r["actions"] if a["type"] == "set_customer")
    assert cust["data"]["match"]["name"] == "Sunita Sharma"
    assert r["garment"] == "blouse"
    assert r["previous"]["values"]["waist"] == 32


def test_parse_flags_change_from_last_fitting(client):
    sunita = client.get("/api/customers", params={"q": "Sunita"}).json()[0]
    r = client.post("/api/parse", json={"text": "kamar 23", "garment": "blouse", "customer_id": sunita["id"]}).json()
    m = r["actions"][0]
    assert m["field"] == "waist" and m["value"] == 23
    assert any(f["code"] == "history" for f in m["flags"])
    assert m["data"]["needs_confirmation"] is True


def test_new_customer_is_not_auto_matched(client):
    r = client.post("/api/parse", json={"text": "nayi customer Sunita Rao", "garment": "blouse"}).json()
    cust = next(a for a in r["actions"] if a["type"] == "set_customer")
    assert "match" not in cust["data"]


def test_complete_order_flow(client):
    order = client.post("/api/orders", json={
        "customer": {"name": "Priya Sharma", "spoken": "प्रिया शर्मा", "phone": "9876543210"},
        "garment": "blouse",
        "measurements": {"length": 14.5, "chest": 36, "waist": 30, "shoulder": 14.75},
        "delivery_date": "2026-12-15", "price": 650, "advance": 200, "notes": "gala deep",
        "transcript": [{"text": "lambai saadhe chaudah", "engine": "browser-stt"}],
    })
    assert order.status_code == 201
    o = order.json()
    assert o["code"].startswith("N-") and o["status"] == "measured"
    assert o["measurements"]["values"]["shoulder"] == 14.75
    assert o["measurements"]["transcript"][0]["text"] == "lambai saadhe chaudah"
    # the new customer is now findable by voice in Devanagari
    found = client.get("/api/customers", params={"q": "प्रिया"}).json()
    assert found[0]["name"] == "Priya Sharma"
    # order moves through the workshop
    upd = client.patch(f"/api/orders/{o['id']}", json={"status": "ready"}).json()
    assert upd["status"] == "ready"
    # measurements are versioned, not overwritten
    second = client.post("/api/orders", json={"customer": {"id": o["customer_id"]}, "garment": "blouse",
                                              "measurements": {"length": 14.75, "chest": 36.5}}).json()
    history = client.get(f"/api/customers/{o['customer_id']}").json()["measurements"]
    assert len(history) == 2 and second["customer_id"] == o["customer_id"]
    latest = client.get(f"/api/customers/{o['customer_id']}/latest", params={"garment": "blouse"}).json()
    assert latest["values"]["length"] == 14.75 and latest["values"]["waist"] == 30


def test_order_validation(client):
    bad = client.post("/api/orders", json={"customer": {"name": "X"}, "garment": "blouse", "measurements": {"chest": 500}})
    assert bad.status_code == 422 and "between 0 and 200" in bad.json()["detail"]["message"]
    assert client.post("/api/orders", json={"customer": {"name": "X"}, "garment": "sofa",
                                            "measurements": {"chest": 36}}).status_code == 422
    assert client.post("/api/orders", json={"customer": {"name": "X"}, "garment": "blouse",
                                            "measurements": {}}).status_code == 422
    assert client.post("/api/orders", json={"customer": {"name": "X"}, "garment": "blouse", "measurements": {"chest": 36},
                                            "price": 100, "advance": 500}).status_code == 422
    assert client.post("/api/orders", json={"customer": {}, "garment": "blouse",
                                            "measurements": {"chest": 36}}).status_code == 422
    assert client.post("/api/orders", json={"customer": {"name": "X", "phone": "12ab"}, "garment": "blouse",
                                            "measurements": {"chest": 36}}).status_code == 422
    assert client.patch("/api/orders/1", json={"status": "lost"}).status_code == 422
    assert client.get("/api/orders/99999").status_code == 404


def test_parse_rejects_empty_text(client):
    assert client.post("/api/parse", json={"text": ""}).status_code == 422


def test_voice_questions(client):
    today = client.post("/api/ask", json={"text": "aaj kiski delivery hai"}).json()
    assert today["intent"] == "due" and today["order_ids"]
    late = client.post("/api/ask", json={"text": "kaun se order late hain"}).json()
    assert late["intent"] == "overdue" and late["order_ids"]
    who = client.post("/api/ask", json={"text": "Sunita ka naap dikhao"}).json()
    assert who["intent"] == "open_customer"


def test_server_speech_reports_missing_keys_honestly(client):
    r = client.post("/api/stt", files={"audio": ("a.wav", b"0" * 2000, "audio/wav")})
    assert r.status_code == 503 and r.json()["detail"]["fallback"] == "browser"
    t = client.post("/api/tts", json={"text": "नमस्ते"})
    assert t.status_code == 503


def test_security_headers(client):
    r = client.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert "microphone=(self)" in r.headers["Permissions-Policy"]
