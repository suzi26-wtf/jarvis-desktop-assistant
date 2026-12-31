from __future__ import annotations

from datetime import datetime

from jarvis_assistant.models import SkillResult
from jarvis_assistant.skills.base import Skill


class DateTimeSkill(Skill):
    name = "date-time"

    def matches(self, text: str) -> bool:
        normalized = text.lower()
        triggers = (
            "what time",
            "current time",
            "what date",
            "today's date",
            "todays date",
            "what day",
        )
        return any(trigger in normalized for trigger in triggers)

    def execute(self, text: str) -> SkillResult:
        now = datetime.now()
        lower = text.lower()
        if "time" in lower:
            return SkillResult(True, f"It is {now.strftime('%H:%M')}.")
        return SkillResult(True, f"Today is {now.strftime('%A, %d %B %Y')}.")
