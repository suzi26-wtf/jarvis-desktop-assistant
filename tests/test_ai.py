from jarvis_assistant.ai import AIProvider, OfflineProvider, build_ai_provider
from jarvis_assistant.config import Settings
from jarvis_assistant.models import ChatMessage


class EchoAI(AIProvider):
    def reply(self, user_text: str) -> str:
        return f"ECHO:{user_text}"


def test_offline_provider_status_and_reply():
    provider = OfflineProvider()
    assert provider.is_configured is False
    assert "OPENAI_API_KEY" in provider.reply("hello")


def test_ai_provider_reply_messages_default():
    provider = EchoAI()
    messages = [
        ChatMessage(role="user", content="first"),
        ChatMessage(role="assistant", content="second"),
        ChatMessage(role="user", content="third"),
    ]
    assert provider.reply_messages(messages) == "ECHO:third"
    assert provider.reply_messages([]) == "ECHO:"


def test_build_ai_provider_offline_when_no_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = Settings.from_env()
    provider = build_ai_provider(settings)
    assert isinstance(provider, OfflineProvider)
