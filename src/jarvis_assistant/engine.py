from __future__ import annotations

import logging
from collections.abc import Callable

from jarvis_assistant.ai import AIProvider
from jarvis_assistant.router import CommandRouter

logger = logging.getLogger(__name__)


class AssistantEngine:
    def __init__(
        self,
        ai_provider: AIProvider,
        on_async_message: Callable[[str], None] | None = None,
    ) -> None:
        self.ai_provider = ai_provider
        self.on_async_message = on_async_message
        self.router = CommandRouter(on_timer_complete=self._timer_complete)

    def process(self, text: str) -> str:
        logger.info("Processing command: %s", text)
        result = self.router.route(text)
        if result.handled:
            return result.response
        return self.ai_provider.reply(text)

    def _timer_complete(self, message: str) -> None:
        if self.on_async_message:
            self.on_async_message(message)
