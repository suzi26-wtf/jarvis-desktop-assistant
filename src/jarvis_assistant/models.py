from dataclasses import dataclass


@dataclass(slots=True)
class SkillResult:
    handled: bool
    response: str = ""
    action: str | None = None


@dataclass(slots=True)
class ChatMessage:
    role: str
    content: str
