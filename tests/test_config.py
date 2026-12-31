from jarvis_assistant.config import Settings


def test_default_settings(monkeypatch):
    keys = [
        "JARVIS_NAME",
        "JARVIS_WAKE_PHRASE",
        "JARVIS_VOICE_ENABLED",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "JARVIS_TTS_RATE",
        "JARVIS_TTS_VOLUME",
        "JARVIS_LISTEN_TIMEOUT",
        "JARVIS_PHRASE_TIME_LIMIT",
        "JARVIS_ALWAYS_ON_TOP",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)

    settings = Settings.from_env()

    assert settings.assistant_name == "JARVIS"
    assert settings.wake_phrase == "wake up buddy"
    assert settings.voice_enabled is False
    assert settings.openai_model == "gpt-4o-mini"


def test_invalid_numeric_env_falls_back_and_clamps(monkeypatch):
    monkeypatch.setenv("JARVIS_TTS_RATE", "not-a-number")
    monkeypatch.setenv("JARVIS_TTS_VOLUME", "2.5")
    monkeypatch.setenv("JARVIS_LISTEN_TIMEOUT", "abc")

    settings = Settings.from_env()

    assert settings.tts_rate == 185
    assert settings.tts_volume == 1.0
    assert settings.listen_timeout == 5.0
