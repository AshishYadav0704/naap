"""Provider adapters against mocked HTTP, plus the LLM guard-rail."""

import asyncio
import base64
import json

import httpx
import pytest

from app.config import Settings
from app.nlu.parser import Context, parse
from app.providers.registry import ProviderError, Providers, extract_json


def run(coro):
    return asyncio.run(coro)


def make(handler, **settings):
    return Providers(Settings(**settings), transport=httpx.MockTransport(handler))


def test_selection_defaults_to_browser_and_rules():
    p = Providers(Settings())
    assert (p.stt_name, p.llm_name, p.tts_name) == ("browser-stt", "rules", "browser-tts")


def test_selection_with_keys():
    p = Providers(Settings(sarvam_api_key="sk", gemini_api_key="g"))
    assert (p.stt_name, p.llm_name, p.tts_name) == ("sarvam-stt", "gemini", "sarvam-tts")
    assert Providers(Settings(sarvam_api_key="sk")).llm_name == "sarvam-llm"
    assert Providers(Settings(openai_api_key="o", llm_provider="openai")).llm_name == "openai"


def test_sarvam_stt_request_and_response():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"] = str(request.url)
        seen["key"] = request.headers.get("api-subscription-key")
        body = request.content.decode("latin-1")
        seen["model"] = "saaras:v3" in body and 'name="mode"' in body
        return httpx.Response(200, json={"transcript": "लंबाई साढ़े 14", "language_code": "hi-IN"})

    p = make(handler, sarvam_api_key="sk_test")
    t = run(p.transcribe(b"RIFF" + b"0" * 2000, "a.wav", "audio/wav", "hi-IN"))
    assert t.text == "लंबाई साढ़े 14" and t.provider == "sarvam-stt"
    assert seen["url"].endswith("/speech-to-text") and seen["key"] == "sk_test" and seen["model"]
    assert p.status()["stt"]["calls"] == 1


def test_bad_key_is_reported_clearly():
    p = make(lambda r: httpx.Response(403, json={"error": "invalid"}), sarvam_api_key="bad")
    with pytest.raises(ProviderError) as err:
        run(p.transcribe(b"0" * 2000, "a.wav", "audio/wav", "hi-IN"))
    assert "rejected" in str(err.value)
    assert p.status()["stt"]["failures"] == 1


def test_sarvam_tts_decodes_audio():
    audio = base64.b64encode(b"RIFFfakewav").decode()
    p = make(lambda r: httpx.Response(200, json={"audios": [audio]}), sarvam_api_key="sk")
    s = run(p.synthesize("कमर बत्तीस", "hi-IN"))
    assert s.audio == b"RIFFfakewav" and s.mime == "audio/wav"


def test_gemini_json_reply():
    def handler(request):
        payload = json.loads(request.content)
        assert payload["generationConfig"]["responseMimeType"] == "application/json"
        assert request.headers["x-goog-api-key"] == "g"
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": '{"tags": ["Deep neck"]}'}]}}]})

    p = make(handler, gemini_api_key="g")
    assert run(p.complete_json("sys", "user")) == {"tags": ["Deep neck"]}


def test_openai_compatible_retries_without_json_mode():
    calls = []

    def handler(request):
        body = json.loads(request.content)
        calls.append("response_format" in body)
        if "response_format" in body:
            return httpx.Response(400, text="response_format not supported")
        return httpx.Response(200, json={"choices": [{"message": {"content": "Sure: {\"ok\": true}"}}]})

    p = make(handler, openai_api_key="o", llm_provider="openai")
    assert run(p.complete_json("s", "u")) == {"ok": True}
    assert calls == [True, False]


def test_extract_json_handles_fences_and_thinking():
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('<think>hmm {"x":0}</think> Result: {"a": {"b": 2}} done') == {"a": {"b": 2}}
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_llm_cannot_invent_measurements(monkeypatch):
    """A number the transcript does not contain is dropped; a real one is kept."""
    from app import assist as assist_mod

    reply = {"measurements": [
        {"field": "waist", "value": 30, "evidence": "kamariya tees"},      # verifiable: 'tees' = 30
        {"field": "chest", "value": 38, "evidence": "chest thirty eight"},  # not in transcript
        {"field": "hip", "value": 44, "evidence": "kamariya tees"},         # evidence does not give 44
    ], "note": None}

    class FakeProviders:
        llm_name = "gemini"

        async def complete_json(self, system, user):
            return reply

    monkeypatch.setattr(assist_mod, "get_providers", lambda: FakeProviders())
    ctx = Context(garment="blouse")
    result = parse("kamariya tees", ctx)
    # rules alone: the number is guessed onto the next checklist field
    guessed = [a for a in result.actions if a.type == "set_measurement"]
    assert guessed[0].field == "length" and guessed[0].data["assigned_by"] == "next"
    result = run(assist_mod.assist(result, ctx))
    got = {a.field: a.value for a in result.actions if a.type == "set_measurement"}
    assert got == {"waist": 30}
    assert result.engine == "rules+gemini"


def test_llm_failure_falls_back_to_rules(monkeypatch):
    from app import assist as assist_mod

    class Broken:
        llm_name = "gemini"

        async def complete_json(self, system, user):
            raise ProviderError("gemini", "HTTP 503")

    monkeypatch.setattr(assist_mod, "get_providers", lambda: Broken())
    ctx = Context(garment="blouse")
    result = run(assist_mod.assist(parse("aaj mausam accha hai", ctx), ctx))
    assert result.engine == "rules (LLM unavailable)"
