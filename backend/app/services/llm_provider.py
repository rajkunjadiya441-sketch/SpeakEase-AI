"""Configurable LLM provider abstraction for structured JSON generation."""
from abc import ABC, abstractmethod
import json
import logging

import httpx

from app.config import get_llm_settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


class LLMNotConfiguredError(LLMError):
    def __init__(self, detail: str = "LLM provider credentials are not configured."):
        super().__init__(503, detail)


class BaseLLMProvider(ABC):
    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        """Send prompts to the configured LLM and return raw text/JSON."""


class OpenAICompatibleProvider(BaseLLMProvider):
    """Supports OpenAI and any OpenAI-compatible chat completions endpoint."""

    def __init__(self, api_key: str, model: str, base_url: str, timeout_seconds: float):
        self.api_key = api_key
        self.model = model or "gpt-4o-mini"
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": 0.4,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise LLMError(504, "LLM provider timed out while generating exercises.") from exc
        except httpx.HTTPError as exc:
            logger.exception("LLM HTTP request failed")
            raise LLMError(503, "LLM provider is unreachable.") from exc

        if response.status_code == 429:
            raise LLMError(429, "LLM provider rate limit reached. Retry shortly.")
        if response.status_code in (401, 403):
            raise LLMError(503, "LLM provider rejected the configured API credentials.")
        if response.status_code >= 500:
            raise LLMError(503, "LLM provider returned an upstream server error.")
        if response.status_code >= 400:
            raise LLMError(502, f"LLM provider rejected the request (HTTP {response.status_code}).")

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError(502, "Unexpected response structure from LLM provider.") from exc

        if not isinstance(content, str) or not content.strip():
            raise LLMError(502, "LLM provider returned an empty response.")
        return content


class GeminiProvider(BaseLLMProvider):
    """Google Gemini generateContent REST adapter."""

    def __init__(self, api_key: str, model: str, base_url: str, timeout_seconds: float):
        self.api_key = api_key
        self.model = model or "gemini-3.5-flash-lite"
        self.base_url = (base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        url = f"{self.base_url}/models/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.4,
                "responseMimeType": "application/json",
            },
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise LLMError(504, "Gemini provider timed out while generating exercises.") from exc
        except httpx.HTTPError as exc:
            logger.exception("Gemini HTTP request failed")
            raise LLMError(503, "Gemini provider is unreachable.") from exc

        if response.status_code == 429:
            raise LLMError(429, "Gemini rate limit reached. Retry shortly.")
        if response.status_code in (401, 403):
            raise LLMError(503, "Gemini rejected the configured API credentials.")
        if response.status_code >= 500:
            raise LLMError(503, "Gemini returned an upstream server error.")
        if response.status_code >= 400:
            raise LLMError(502, f"Gemini rejected the request (HTTP {response.status_code}).")

        try:
            data = response.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError(502, "Unexpected response structure from Gemini provider.") from exc

        if not isinstance(text, str) or not text.strip():
            raise LLMError(502, "Gemini returned an empty response.")
        return text


def get_llm_provider() -> BaseLLMProvider:
    settings = get_llm_settings()
    provider = settings["provider"]
    api_key = settings["api_key"]
    if not provider or not api_key:
        raise LLMNotConfiguredError(
            "LLM exercise generation is not configured. Set LLM_PROVIDER and LLM_API_KEY in the backend environment, or select from the predefined exercise library."
        )
    if provider in ("openai", "openai_compatible"):
        return OpenAICompatibleProvider(
            api_key=api_key,
            model=settings["model"],
            base_url=settings["base_url"],
            timeout_seconds=settings["timeout_seconds"],
        )
    if provider in ("gemini", "google"):
        return GeminiProvider(
            api_key=api_key,
            model=settings["model"],
            base_url=settings["base_url"],
            timeout_seconds=settings["timeout_seconds"],
        )
    raise LLMNotConfiguredError(
        f"Unsupported LLM_PROVIDER '{provider}'. Supported values: openai, openai_compatible, gemini."
    )


def strip_json_fences(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def parse_json_object(raw_text: str) -> dict:
    cleaned = strip_json_fences(raw_text)
    if not cleaned:
        raise LLMError(502, "LLM returned an empty JSON payload.")
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMError(502, f"LLM returned malformed JSON: {exc.msg}") from exc
    if not isinstance(parsed, dict):
        raise LLMError(502, "LLM response root must be a JSON object.")
    return parsed
