from __future__ import annotations

import re
import threading
from collections.abc import Callable

from jarvis_assistant.models import SkillResult
from jarvis_assistant.skills.base import Skill

_TIMER_RE = re.compile(
    r"(?:set|start)?\s*(?:a\s*)?timer\s*(?:for\s*)?"
    r"(?P<value>\d+)\s*(?P<unit>seconds?|secs?|minutes?|mins?)",
    re.IGNORECASE,
)


class TimerSkill(Skill):
    name = "timer"

    def __init__(self, on_complete: Callable[[str], None] | None = None) -> None:
        self._on_complete = on_complete

    def matches(self, text: str) -> bool:
        return "timer" in text.lower()

    def execute(self, text: str) -> SkillResult:
        match = _TIMER_RE.search(text)
        if not match:
            return SkillResult(True, "Try: set a timer for 10 seconds or 5 minutes.")

        value = int(match.group("value"))
        unit = match.group("unit").lower()
        seconds = value * 60 if unit.startswith(("minute", "min")) else value

        if seconds <= 0 or seconds > 24 * 60 * 60:
            return SkillResult(True, "Timers must be between 1 second and 24 hours.")

        timer = threading.Timer(seconds, self._finish, args=(value, unit))
        timer.daemon = True
        timer.start()

        return SkillResult(True, f"Timer started for {value} {unit}.")

    def _finish(self, value: int, unit: str) -> None:
        if self._on_complete:
            self._on_complete(f"Timer complete: {value} {unit}.")
