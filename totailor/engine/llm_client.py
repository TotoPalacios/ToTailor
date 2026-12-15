"""Unified LLM structured-output client with automatic offline fallback."""

from __future__ import annotations

import json
import os
from typing import TypeVar

import httpx
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """Zero-SDK HTTP client supporting OpenAI, Gemini, and Anthropic JSON outputs."""

    def __init__(self, provider: str | None = None, timeout: float = 30.0) -> None:
        self.timeout = timeout
        self.provider = (provider or os.getenv("TOTAILOR_LLM_PROVIDER", "auto")).lower()
        self.openai_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.anthropic_key = os.getenv("ANTHROPIC_API_KEY", "").strip()

    def active_provider(self) -> str | None:
        if self.provider == "none" or self.provider == "offline":
            return None
        if self.provider == "openai" and self.openai_key:
            return "openai"
        if self.provider == "gemini" and self.gemini_key:
            return "gemini"
        if self.provider == "anthropic" and self.anthropic_key:
            return "anthropic"
        if self.provider == "auto":
            if self.openai_key:
                return "openai"
            if self.gemini_key:
                return "gemini"
            if self.anthropic_key:
                return "anthropic"
        return None

    def is_available(self) -> bool:
        return self.active_provider() is not None

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
    ) -> T | None:
        provider = self.active_provider()
        if not provider:
            return None

        schema_json = json.dumps(schema.model_json_schema(), indent=2)
        full_user = (
            f"{user_prompt}\n\n"
            f"Return ONLY a valid JSON object strictly conforming to this JSON Schema:\n"
            f"```json\n{schema_json}\n```"
        )

        raw_text: str | None = None
        if provider == "openai":
            raw_text = self._call_openai(system_prompt, full_user)
        elif provider == "gemini":
            raw_text = self._call_gemini(system_prompt, full_user)
        elif provider == "anthropic":
            raw_text = self._call_anthropic(system_prompt, full_user)

        if not raw_text:
            return None

        cleaned = self._extract_json_block(raw_text)
        return schema.model_validate_json(cleaned)

    @staticmethod
    def _extract_json_block(text: str) -> str:
        stripped = text.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            stripped = "\n".join(lines).strip()
        start = stripped.find("{")
        end = stripped.rfind("}")
        if start != -1 and end != -1 and end > start:
            return stripped[start : end + 1]
        return stripped

    def _call_openai(self, system_prompt: str, user_prompt: str) -> str:
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        payload = {
            "model": model,
            "temperature": 0.15,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        return data["choices"][0]["message"]["content"]

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> str:
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            f"?key={self.gemini_key}"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.15,
                "responseMimeType": "application/json",
            },
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]

    def _call_anthropic(self, system_prompt: str, user_prompt: str) -> str:
        model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        payload = {
            "model": model,
            "max_tokens": 3000,
            "temperature": 0.15,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        headers = {
            "x-api-key": self.anthropic_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        return data["content"][0]["text"]
