from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections.abc import Sequence

from jarvis_assistant.config import Settings
from jarvis_assistant.models import ChatMessage

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are JARVIS, a concise, capable desktop AI assistant.
Be useful, technically accurate, calm, and direct.
Do not claim you performed desktop actions unless the local application actually performed them.
Prefer concise answers unless the user requests detail.
"""


class AIProvider(ABC):
    @property
    def is_configured(self) -> bool:
        return True

    @abstractmethod
    def reply(self, user_text: str) -> str:
        raise NotImplementedError

    def reply_messages(self, messages: Sequence[ChatMessage]) -> str:
        """Reply using conversation history; defaults to the latest message."""
        if not messages:
            return self.reply("")
        return self.reply(messages[-1].content)


class OfflineProvider(AIProvider):
    @property
    def is_configured(self) -> bool:
        return False

    def reply(self, user_text: str) -> str:
        del user_text
        return (
            "I don't have a local skill for that yet. "
            "Add an OPENAI_API_KEY to .env to enable the conversational AI fallback."
        )


class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str, model: str, *, timeout: float = 30.0) -> None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError(
                "OpenAI support requires the 'openai' package. Run: pip install -e ."
            ) from exc

        self._client = OpenAI(api_key=api_key, timeout=timeout, max_retries=2)
        self._model = model

    def reply(self, user_text: str) -> str:
        return self._request(user_text)

    def reply_messages(self, messages: Sequence[ChatMessage]) -> str:
        if not messages:
            return self.reply("")
        payload = [{"role": m.role, "content": m.content} for m in messages]
        return self._request(payload)

    def _request(self, input_payload: str | list[dict[str, str]]) -> str:
        from openai import (
            APIConnectionError,
            APIStatusError,
            APITimeoutError,
            AuthenticationError,
            RateLimitError,
        )

        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=SYSTEM_PROMPT,
                input=input_payload,
            )
            text = (response.output_text or "").strip()
            return text or "I received an empty response from the AI provider."
        except AuthenticationError:
            logger.error("OpenAI authentication failed")
            return "OpenAI authentication failed. Check your OPENAI_API_KEY in .env."
        except RateLimitError:
            logger.warning("OpenAI rate limit or quota exceeded")
            return "OpenAI rate limit or quota reached. Please try again shortly."
        except APITimeoutError:
            logger.warning("OpenAI request timed out")
            return "The AI request timed out. Please try again."
        except APIConnectionError:
            logger.warning("OpenAI connection error")
            return "Unable to reach the AI service. Check your internet connection."
        except APIStatusError as exc:
            logger.exception("OpenAI API error (status=%s)", exc.status_code)
            return f"The AI service returned an error (HTTP {exc.status_code})."
        except Exception:
            logger.exception("OpenAI request failed")
            return "The AI service is unavailable right now. Check your API key, model, and connection."


def build_ai_provider(settings: Settings) -> AIProvider:
    if settings.openai_api_key:
        return OpenAIProvider(settings.openai_api_key, settings.openai_model)
    return OfflineProvider()
