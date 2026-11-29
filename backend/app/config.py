"""Runtime configuration.

Every setting has a safe default so the app starts with no .env file and no
API keys. Keys only *upgrade* the voice pipeline; they are never required.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache

# Values people commonly leave in a copied .env.example. Treat them as "not set".
_PLACEHOLDERS = {"", "changeme", "your-key-here", "your_api_key", "xxx", "none", "null"}


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name, default)
    return value.strip() if isinstance(value, str) else default


def _key(name: str) -> str:
    value = _env(name)
    return "" if value.lower() in _PLACEHOLDERS or value.startswith("<") else value


def _float(name: str, default: float) -> float:
    try:
        return float(_env(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    app_name: str = "Bolo"
    data_dir: str = "/data"
    database_path: str = "/data/app.db"
    seed_demo_data: bool = True

    # Provider selection: "auto" picks the first configured provider in order.
    stt_provider: str = "auto"  # auto | sarvam | openai | browser
    llm_provider: str = "auto"  # auto | gemini | sarvam | openai | rules
    tts_provider: str = "auto"  # auto | sarvam | browser

    sarvam_api_key: str = ""
    sarvam_base_url: str = "https://api.sarvam.ai"
    sarvam_stt_model: str = "saaras:v3"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "shubh"
    sarvam_llm_model: str = "sarvam-30b"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-6-luna"
    openai_stt_model: str = "gpt-4o-mini-transcribe"

    request_timeout: float = 20.0
    max_audio_bytes: int = 8 * 1024 * 1024
    cors_origins: list[str] = field(default_factory=list)

    @property
    def sarvam_enabled(self) -> bool:
        return bool(self.sarvam_api_key)

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def openai_enabled(self) -> bool:
        return bool(self.openai_api_key)


def load_settings() -> Settings:
    data_dir = _env("DATA_DIR", "/data")
    return Settings(
        app_name=_env("APP_NAME", "Bolo"),
        data_dir=data_dir,
        database_path=_env("DATABASE_PATH", os.path.join(data_dir, "app.db")),
        seed_demo_data=_env("SEED_DEMO_DATA", "true").lower() not in {"0", "false", "no"},
        stt_provider=_env("STT_PROVIDER", "auto").lower(),
        llm_provider=_env("LLM_PROVIDER", "auto").lower(),
        tts_provider=_env("TTS_PROVIDER", "auto").lower(),
        sarvam_api_key=_key("SARVAM_API_KEY"),
        sarvam_base_url=_env("SARVAM_BASE_URL", "https://api.sarvam.ai").rstrip("/"),
        sarvam_stt_model=_env("SARVAM_STT_MODEL", "saaras:v3"),
        sarvam_tts_model=_env("SARVAM_TTS_MODEL", "bulbul:v3"),
        sarvam_tts_speaker=_env("SARVAM_TTS_SPEAKER", "shubh"),
        sarvam_llm_model=_env("SARVAM_LLM_MODEL", "sarvam-30b"),
        gemini_api_key=_key("GEMINI_API_KEY"),
        gemini_model=_env("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        openai_api_key=_key("OPENAI_API_KEY"),
        openai_base_url=_env("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        openai_model=_env("OPENAI_MODEL", "gpt-6-luna"),
        openai_stt_model=_env("OPENAI_STT_MODEL", "gpt-4o-mini-transcribe"),
        request_timeout=_float("PROVIDER_TIMEOUT_SECONDS", 20.0),
        cors_origins=[o.strip() for o in _env("CORS_ORIGINS").split(",") if o.strip()],
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()
