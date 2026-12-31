from __future__ import annotations

import webbrowser
from urllib.parse import quote_plus

from jarvis_assistant.models import SkillResult
from jarvis_assistant.skills.base import Skill


class SearchSkill(Skill):
    name = "search"

    PREFIXES = (
        "search for ",
        "search the web for ",
        "google ",
    )

    def matches(self, text: str) -> bool:
        lower = text.lower().strip()
        return any(lower.startswith(prefix) for prefix in self.PREFIXES)

    def execute(self, text: str) -> SkillResult:
        query = text.strip()
        lower = query.lower()
        for prefix in self.PREFIXES:
            if lower.startswith(prefix):
                query = query[len(prefix):].strip()
                break

        if not query:
            return SkillResult(True, "Tell me what you want me to search for.")

        url = f"https://www.google.com/search?q={quote_plus(query)}"
        webbrowser.open(url)
        return SkillResult(True, f"Searching the web for {query}.")
