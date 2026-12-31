from __future__ import annotations

import logging
import os
from dataclasses import dataclass

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

DEFAULT_OPENAI_MODEL = "gpt-4o-mini"


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _as_int(value: str | None, default: int, *, minimum: int = 1) -> int:
    if value is None or not value.strip():
        return default
    try:
        return max(minimum, int(value.strip()))
    except ValueError:
        logger.warning("Invalid integer config value %r; using default %d", value, default)
        return default


def _as_float(
    value: str | None,
    default: float,
    *,
    minimum: float = 0.0,
    maximum: float | None = None,
) -> float:
    if value is None or not value.strip():
        return default
    try:
        parsed = float(value.strip())
    except ValueError:
        logger.warning("Invalid float config value %r; using default %s", value, default)
        return default
    parsed = max(minimum, parsed)
    if maximum is not None:
        parsed = min(maximum, parsed)
    return parsed


@dataclass(frozen=True, slots=True)
class Settings:
    assistant_name: str
    wake_phrase: str
    voice_enabled: bool
    openai_api_key: str | None
    openai_model: str
    tts_rate: int
    tts_volume: float
    listen_timeout: float
    phrase_time_limit: float
    always_on_top: bool

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv()
        key = os.getenv("OPENAI_API_KEY", "").strip() or None
        model = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip() or DEFAULT_OPENAI_MODEL
        return cls(
            assistant_name=os.getenv("JARVIS_NAME", "JARVIS").strip() or "JARVIS",
            wake_phrase=os.getenv("JARVIS_WAKE_PHRASE", "wake up buddy").strip().lower(),
            voice_enabled=_as_bool(os.getenv("JARVIS_VOICE_ENABLED"), False),
            openai_api_key=key,
            openai_model=model,
            tts_rate=_as_int(os.getenv("JARVIS_TTS_RATE"), 185, minimum=50),
            tts_volume=_as_float(os.getenv("JARVIS_TTS_VOLUME"), 1.0, minimum=0.0, maximum=1.0),
            listen_timeout=_as_float(os.getenv("JARVIS_LISTEN_TIMEOUT"), 5.0, minimum=0.5),
            phrase_time_limit=_as_float(os.getenv("JARVIS_PHRASE_TIME_LIMIT"), 12.0, minimum=1.0),
            always_on_top=_as_bool(os.getenv("JARVIS_ALWAYS_ON_TOP"), False),
        )
