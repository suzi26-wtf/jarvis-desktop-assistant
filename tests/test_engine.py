from jarvis_assistant.ai import AIProvider
from jarvis_assistant.engine import AssistantEngine


class FakeAI(AIProvider):
    def reply(self, user_text: str) -> str:
        return f"AI:{user_text}"


def test_engine_uses_local_skill_first():
    engine = AssistantEngine(FakeAI())
    response = engine.process("hello")
    assert "ready" in response.lower()


def test_engine_uses_ai_fallback():
    engine = AssistantEngine(FakeAI())
    response = engine.process("explain polymorphism")
    assert response == "AI:explain polymorphism"
