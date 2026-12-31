from __future__ import annotations

import platform

import psutil

from jarvis_assistant.models import SkillResult
from jarvis_assistant.skills.base import Skill


class SystemSkill(Skill):
    name = "system"

    def matches(self, text: str) -> bool:
        lower = text.lower()
        triggers = (
            "system status",
            "system info",
            "computer status",
            "cpu usage",
            "memory usage",
        )
        return any(trigger in lower for trigger in triggers)

    def execute(self, text: str) -> SkillResult:
        cpu = psutil.cpu_percent(interval=0.15)
        memory = psutil.virtual_memory()
        return SkillResult(
            True,
            (
                f"{platform.system()} {platform.release()}. "
                f"CPU usage is {cpu:.0f}%. "
                f"Memory usage is {memory.percent:.0f}% "
                f"of {memory.total / (1024**3):.1f} GB."
            ),
        )
