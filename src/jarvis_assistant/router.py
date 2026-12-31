from __future__ import annotations

from collections.abc import Callable

from jarvis_assistant.models import SkillResult
from jarvis_assistant.skills import (
    DateTimeSkill,
    LaunchSkill,
    SearchSkill,
    SystemSkill,
    TimerSkill,
)
from jarvis_assistant.skills.base import Skill


class CommandRouter:
    def __init__(self, on_timer_complete: Callable[[str], None] | None = None) -> None:
        self.skills: list[Skill] = [
            DateTimeSkill(),
            TimerSkill(on_complete=on_timer_complete),
            SystemSkill(),
            SearchSkill(),
            LaunchSkill(),
        ]

    def route(self, text: str) -> SkillResult:
        normalized = text.strip()
        if not normalized:
            return SkillResult(True, "I didn't receive a command.")

        lower = normalized.lower()

        if lower in {"hello", "hi", "hey", "hello jarvis", "hey jarvis"}:
            return SkillResult(True, "Online and ready. What can I help you with?")

        if any(
            phrase in lower
            for phrase in (
                "what can you do",
                "help me",
                "show commands",
                "your capabilities",
            )
        ):
            return SkillResult(
                True,
                (
                    "I can tell the time and date, launch approved apps and websites, "
                    "search the web, report system status, run timers, and use an AI "
                    "provider for questions that don't match a local skill."
                ),
            )

        for skill in self.skills:
            if skill.matches(normalized):
                return skill.execute(normalized)

        return SkillResult(False)
