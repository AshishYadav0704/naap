"""HTTP adapters for speech-to-text, language understanding and text-to-speech.

Nothing here is required for the app to run. When a provider is not configured
(or fails), callers fall back to the browser (speech) or the built-in rule
engine (understanding), and the UI says so.
"""

from __future__ import annotations

import base64
import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from ..config import Settings, get_settings

log = logging.getLogger("bolo.providers")

LANG_ISO = {
    "hi-IN": "hi", "en-IN": "en", "bn-IN": "bn", "ta-IN": "ta", "te-IN": "te",
    "mr-IN": "mr", "gu-IN": "gu", "kn-IN": "kn", "ml-IN": "ml", "pa-IN": "pa", "od-IN": "or",
}

LABELS = {
    "browser-stt": "Browser speech recognition",
    "sarvam-stt": "Sarvam speech-to-text",
    "openai-stt": "OpenAI transcription",
    "rules": "Built-in Hinglish parser",
    "gemini": "Google Gemini",
    "sarvam-llm": "Sarvam LLM",
    "openai": "OpenAI-compatible LLM",
    "browser-tts": "Browser voice",
    "sarvam-tts": "Sarvam Bulbul voice",
}


class ProviderError(RuntimeError):
    def __init__(self, provider: str, message: str, status: int | None = None):
        super().__init__(f"{provider}: {message}")
        self.provider = provider
        self.status = status


@dataclass
class Transcript:
    text: str
    language: str | None
    provider: str
    latency_ms: int


@dataclass
class Speech:
    audio: bytes
    mime: str
    provider: str


@dataclass
class _Health:
    last_ok: float | None = None
    last_error: str | None = None
    last_error_at: float | None = None
    last_latency_ms: int | None = None
    calls: int = 0
    failures: int = 0

    def ok(self, started: float) -> None:
        self.calls += 1
        self.last_ok = time.time()
        self.last_latency_ms = int((time.perf_counter() - started) * 1000)

    def fail(self, err: Exception) -> None:
        self.calls += 1
        self.failures += 1
        self.last_error = str(err)[:240]
        self.last_error_at = time.time()


def extract_json(text: str) -> dict[str, Any]:
    """Pull the first JSON object out of a model reply.

    Handles ```json fences, <think>...</think> preambles and trailing prose.
    """
    if not text:
        raise ValueError("empty model reply")
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.M).strip()
    try:
        value = json.loads(cleaned)
        if isinstance(value, dict):
            return value
    except json.JSONDecodeError:
        pass
    start = cleaned.find("{")
    while start != -1:
        depth, in_str, escape = 0, False, False
        for i in range(start, len(cleaned)):
            ch = cleaned[i]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        value = json.loads(cleaned[start : i + 1])
                        if isinstance(value, dict):
                            return value
                    except json.JSONDecodeError:
                        break
        start = cleaned.find("{", start + 1)
    raise ValueError("no JSON object in model reply")


class Providers:
    """Chooses and calls the configured providers."""

    def __init__(self, settings: Settings | None = None, transport: httpx.AsyncBaseTransport | None = None):
        self.s = settings or get_settings()
        self._transport = transport  # injected in tests
        self.health: dict[str, _Health] = {"stt": _Health(), "llm": _Health(), "tts": _Health()}

    # ----- selection -------------------------------------------------------
    @property
    def stt_name(self) -> str:
        choice = self.s.stt_provider
        if choice == "sarvam" and self.s.sarvam_enabled:
            return "sarvam-stt"
        if choice == "openai" and self.s.openai_enabled:
            return "openai-stt"
        if choice == "auto":
            if self.s.sarvam_enabled:
                return "sarvam-stt"
            if self.s.openai_enabled:
                return "openai-stt"
        return "browser-stt"

    @property
    def llm_name(self) -> str:
        choice = self.s.llm_provider
        available = {
            "gemini": self.s.gemini_enabled,
            "openai": self.s.openai_enabled,
            "sarvam": self.s.sarvam_enabled,
        }
        if choice in available and available[choice]:
            return "sarvam-llm" if choice == "sarvam" else choice
        if choice == "auto":
            for name in ("gemini", "openai", "sarvam"):
                if available[name]:
                    return "sarvam-llm" if name == "sarvam" else name
        return "rules"

    @property
    def tts_name(self) -> str:
        if self.s.tts_provider in {"auto", "sarvam"} and self.s.sarvam_enabled:
            return "sarvam-tts"
        return "browser-tts"

    def status(self) -> dict[str, Any]:
        def block(kind: str, name: str, model: str | None) -> dict[str, Any]:
            h = self.health[kind]
            return {
                "id": name,
                "label": LABELS[name],
                "model": model,
                "runs_on": "browser" if name.startswith("browser") else ("server" if name == "rules" else "cloud"),
                "calls": h.calls,
                "failures": h.failures,
                "last_latency_ms": h.last_latency_ms,
                "last_error": h.last_error,
            }

        stt_model = {"sarvam-stt": self.s.sarvam_stt_model, "openai-stt": self.s.openai_stt_model}.get(self.stt_name)
        llm_model = {
            "gemini": self.s.gemini_model,
            "sarvam-llm": self.s.sarvam_llm_model,
            "openai": self.s.openai_model,
        }.get(self.llm_name)
        tts_model = self.s.sarvam_tts_model if self.tts_name == "sarvam-tts" else None
        return {
            "stt": block("stt", self.stt_name, stt_model),
            "llm": block("llm", self.llm_name, llm_model),
            "tts": block("tts", self.tts_name, tts_model),
            "keys_configured": {
                "sarvam": self.s.sarvam_enabled,
                "gemini": self.s.gemini_enabled,
                "openai": self.s.openai_enabled,
            },
        }

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=self.s.request_timeout, transport=self._transport, trust_env=True)

    # ----- speech-to-text --------------------------------------------------
    async def transcribe(
        self, audio: bytes, filename: str, mime: str, language: str | None, hint: str = ""
    ) -> Transcript:
        name = self.stt_name
        if name == "browser-stt":
            raise ProviderError("stt", "no server speech-to-text configured; the browser handles recognition")
        started = time.perf_counter()
        try:
            async with self._client() as client:
                if name == "sarvam-stt":
                    text, lang = await self._sarvam_stt(client, audio, filename, mime, language)
                else:
                    text, lang = await self._openai_stt(client, audio, filename, mime, language, hint)
        except ProviderError as err:
            self.health["stt"].fail(err)
            raise
        except (httpx.HTTPError, ValueError, KeyError) as err:
            self.health["stt"].fail(err)
            raise ProviderError(name, f"request failed: {err}") from err
        self.health["stt"].ok(started)
        return Transcript(text=text.strip(), language=lang or language, provider=name,
                          latency_ms=self.health["stt"].last_latency_ms or 0)

    async def _sarvam_stt(self, client, audio, filename, mime, language):
        data = {"model": self.s.sarvam_stt_model, "language_code": language or "unknown"}
        if self.s.sarvam_stt_model.startswith("saaras"):
            data["mode"] = "transcribe"
        resp = await client.post(
            f"{self.s.sarvam_base_url}/speech-to-text",
            headers={"api-subscription-key": self.s.sarvam_api_key},
            data=data,
            files={"file": (filename, audio, mime)},
        )
        _raise_for(resp, "sarvam-stt")
        body = resp.json()
        return body.get("transcript", ""), body.get("language_code")

    async def _openai_stt(self, client, audio, filename, mime, language, hint):
        data: dict[str, str] = {"model": self.s.openai_stt_model}
        iso = LANG_ISO.get(language or "")
        if iso:
            data["language"] = iso
        if hint:
            data["prompt"] = hint[:800]
        resp = await client.post(
            f"{self.s.openai_base_url}/audio/transcriptions",
            headers={"Authorization": f"Bearer {self.s.openai_api_key}"},
            data=data,
            files={"file": (filename, audio, mime)},
        )
        _raise_for(resp, "openai-stt")
        return resp.json().get("text", ""), language

    # ----- language understanding -----------------------------------------
    async def complete_json(self, system: str, user: str) -> dict[str, Any]:
        name = self.llm_name
        if name == "rules":
            raise ProviderError("llm", "no LLM configured")
        started = time.perf_counter()
        try:
            async with self._client() as client:
                if name == "gemini":
                    text = await self._gemini(client, system, user)
                elif name == "sarvam-llm":
                    text = await self._chat(client, f"{self.s.sarvam_base_url}/v1/chat/completions",
                                            {"api-subscription-key": self.s.sarvam_api_key,
                                             "Authorization": f"Bearer {self.s.sarvam_api_key}"},
                                            self.s.sarvam_llm_model, system, user, json_mode=False)
                else:
                    text = await self._chat(client, f"{self.s.openai_base_url}/chat/completions",
                                            {"Authorization": f"Bearer {self.s.openai_api_key}"},
                                            self.s.openai_model, system, user, json_mode=True)
            result = extract_json(text)
        except ProviderError as err:
            self.health["llm"].fail(err)
            raise
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as err:
            self.health["llm"].fail(err)
            raise ProviderError(name, f"request failed: {err}") from err
        self.health["llm"].ok(started)
        return result

    async def _gemini(self, client, system, user) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.s.gemini_model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        resp = await client.post(url, headers={"x-goog-api-key": self.s.gemini_api_key}, json=payload)
        _raise_for(resp, "gemini")
        parts = resp.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))

    async def _chat(self, client, url, headers, model, system, user, json_mode: bool) -> str:
        payload: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code == 400 and json_mode and "response_format" in resp.text:
            payload.pop("response_format")
            resp = await client.post(url, headers=headers, json=payload)
        _raise_for(resp, "llm")
        return resp.json()["choices"][0]["message"]["content"] or ""

    # ----- text-to-speech --------------------------------------------------
    async def synthesize(self, text: str, language: str) -> Speech:
        if self.tts_name != "sarvam-tts":
            raise ProviderError("tts", "no server voice configured; the browser speaks replies")
        started = time.perf_counter()
        payload = {
            "text": text[:2400],
            "target_language_code": language if language in LANG_ISO else "hi-IN",
            "model": self.s.sarvam_tts_model,
            "speaker": self.s.sarvam_tts_speaker,
        }
        try:
            async with self._client() as client:
                resp = await client.post(
                    f"{self.s.sarvam_base_url}/text-to-speech",
                    headers={"api-subscription-key": self.s.sarvam_api_key},
                    json=payload,
                )
                _raise_for(resp, "sarvam-tts")
                audio = base64.b64decode(resp.json()["audios"][0])
        except ProviderError as err:
            self.health["tts"].fail(err)
            raise
        except (httpx.HTTPError, ValueError, KeyError, IndexError) as err:
            self.health["tts"].fail(err)
            raise ProviderError("sarvam-tts", f"request failed: {err}") from err
        self.health["tts"].ok(started)
        return Speech(audio=audio, mime="audio/wav", provider="sarvam-tts")


def _raise_for(resp: httpx.Response, provider: str) -> None:
    if resp.status_code >= 400:
        detail = resp.text[:200].replace("\n", " ")
        if resp.status_code in (401, 403):
            detail = "the API key was rejected (check it in .env)"
        elif resp.status_code == 429:
            detail = "rate limit or quota exceeded"
        raise ProviderError(provider, f"HTTP {resp.status_code}: {detail}", resp.status_code)


_registry: Providers | None = None


def get_providers() -> Providers:
    global _registry
    if _registry is None:
        _registry = Providers()
    return _registry


def reset_providers(p: Providers | None = None) -> None:
    """Test hook."""
    global _registry
    _registry = p
