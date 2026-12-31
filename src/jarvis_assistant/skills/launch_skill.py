from __future__ import annotations

import platform
import subprocess
import webbrowser
from pathlib import Path

from jarvis_assistant.models import SkillResult
from jarvis_assistant.skills.base import Skill

WEBSITES = {
    "youtube": "https://www.youtube.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "google": "https://www.google.com",
    "linkedin": "https://www.linkedin.com",
}


class LaunchSkill(Skill):
    name = "launch"

    def matches(self, text: str) -> bool:
        lower = text.lower().strip()
        return lower.startswith(("open ", "launch ", "start "))

    def execute(self, text: str) -> SkillResult:
        target = text.lower().strip()
        for prefix in ("open ", "launch ", "start "):
            if target.startswith(prefix):
                target = target[len(prefix):].strip()
                break

        if target in WEBSITES:
            webbrowser.open(WEBSITES[target])
            return SkillResult(True, f"Opening {target.title()}.")

        app_result = self._launch_approved_app(target)
        if app_result:
            return SkillResult(True, app_result)

        return SkillResult(
            True,
            (
                f"I won't execute arbitrary programs. '{target}' is not on the approved launch list. "
                "Add it explicitly in LaunchSkill if you trust it."
            ),
        )

    def _launch_approved_app(self, target: str) -> str | None:
        system = platform.system().lower()

        if system == "windows":
            commands = {
                "calculator": ["calc.exe"],
                "calc": ["calc.exe"],
                "notepad": ["notepad.exe"],
                "terminal": ["cmd.exe"],
                "command prompt": ["cmd.exe"],
            }
        elif system == "darwin":
            commands = {
                "calculator": ["open", "-a", "Calculator"],
                "textedit": ["open", "-a", "TextEdit"],
                "terminal": ["open", "-a", "Terminal"],
            }
        else:
            commands = {
                "calculator": ["gnome-calculator"],
                "terminal": ["x-terminal-emulator"],
            }

        command = commands.get(target)
        if not command:
            return None

        try:
            subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=str(Path.home()),
            )
        except OSError:
            return f"I found {target}, but the operating system could not launch it."

        return f"Opening {target.title()}."
