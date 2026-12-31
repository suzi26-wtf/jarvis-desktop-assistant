from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from jarvis_assistant.ai import build_ai_provider
from jarvis_assistant.config import Settings
from jarvis_assistant.engine import AssistantEngine
from jarvis_assistant.logging_config import configure_logging
from jarvis_assistant.ui.main_window import MainWindow


def main() -> None:
    configure_logging()
    settings = Settings.from_env()

    app = QApplication(sys.argv)
    app.setApplicationName(settings.assistant_name)

    provider = build_ai_provider(settings)
    engine = AssistantEngine(provider)
    window = MainWindow(settings, engine)
    window.show()

    raise SystemExit(app.exec())
