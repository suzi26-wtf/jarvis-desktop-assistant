from __future__ import annotations

from abc import ABC, abstractmethod

from jarvis_assistant.models import SkillResult


class Skill(ABC):
    name = "skill"

    @abstractmethod
    def matches(self, text: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def execute(self, text: str) -> SkillResult:
        raise NotImplementedError
