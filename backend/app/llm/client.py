from __future__ import annotations

import asyncio
import json
import logging
import re
from collections.abc import AsyncGenerator
from typing import TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from app.config import settings
from app.llm.mock_engine import MockLLMEngine

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMGateway:
    """Provider-agnostic OpenAI-compatible LLM client with dual-model routing,
    4-stage structured output fallback, and seamless Mock mode."""

    def __init__(self) -> None:
        self.mock = MockLLMEngine()
        self._semaphore = asyncio.Semaphore(settings.llm_max_concurrency)
        self._fast_client: AsyncOpenAI | None = None
        self._smart_client: AsyncOpenAI | None = None
        self._client_sig: tuple[str, str, str, str] | None = None

    def _ensure_clients(self) -> tuple[AsyncOpenAI, AsyncOpenAI]:
        sig = (
            settings.effective_fast_base_url,
            settings.effective_fast_api_key,
            settings.effective_smart_base_url,
            settings.effective_smart_api_key,
        )
        if self._client_sig != sig or self._fast_client is None or self._smart_client is None:
            self._fast_client = AsyncOpenAI(
                base_url=settings.effective_fast_base_url,
                api_key=settings.effective_fast_api_key or "dummy",
                timeout=settings.llm_timeout_seconds,
            )
            self._smart_client = AsyncOpenAI(
                base_url=settings.effective_smart_base_url,
                api_key=settings.effective_smart_api_key or "dummy",
                timeout=settings.llm_timeout_seconds,
            )
            self._client_sig = sig
        return self._fast_client, self._smart_client

    async def stream_text(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        tier: str = "smart",
        temperature: float | None = None,
    ) -> AsyncGenerator[str, None]:
        fast_client, smart_client = self._ensure_clients()
        client = smart_client if tier == "smart" else fast_client
        model = settings.smart_model if tier == "smart" else settings.fast_model
        temp = temperature if temperature is not None else settings.llm_temperature_chat

        full_messages = [{"role": "system", "content": system_prompt}, *messages]
        async with self._semaphore:
            stream = await client.chat.completions.create(
                model=model,
                messages=full_messages,  # type: ignore[arg-type]
                temperature=temp,
                stream=True,
                max_tokens=220,
            )
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

    async def generate_text(
        self,
        prompt: str,
        tier: str = "fast",
        temperature: float = 0.75,
        max_tokens: int = 240,
    ) -> str:
        fast_client, smart_client = self._ensure_clients()
        client = smart_client if tier == "smart" else fast_client
        model = settings.smart_model if tier == "smart" else settings.fast_model
        async with self._semaphore:
            resp = await client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return (resp.choices[0].message.content or "").strip()

    async def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        fallback: T,
        tier: str = "fast",
        temperature: float | None = None,
    ) -> T:
        """4-stage fallback parser:
        1) response_format=json_object
        2) plain completion + regex JSON block extraction
        3) single repair retry with validation error
        4) safe domain fallback
        """
        fast_client, smart_client = self._ensure_clients()
        client = smart_client if tier == "smart" else fast_client
        model = settings.smart_model if tier == "smart" else settings.fast_model
        temp = temperature if temperature is not None else settings.llm_temperature_judge

        raw_text = ""
        async with self._semaphore:
            # Stage 1: json_object
            try:
                resp = await client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temp,
                    response_format={"type": "json_object"},
                    max_tokens=900,
                )
                raw_text = (resp.choices[0].message.content or "").strip()
            except Exception as exc:
                logger.warning("json_object unsupported or failed (%s), falling back to plain mode", exc)
                # Stage 2: plain mode
                try:
                    resp = await client.chat.completions.create(
                        model=model,
                        messages=[
                            {
                                "role": "user",
                                "content": prompt + "\n\n注意：仅输出合法 JSON，不要包含 Markdown 说明。",
                            }
                        ],
                        temperature=temp,
                        max_tokens=900,
                    )
                    raw_text = (resp.choices[0].message.content or "").strip()
                except Exception as exc2:
                    logger.error("LLM plain call failed: %s", exc2)
                    return fallback

        parsed, err = self._parse_json_to_model(raw_text, schema)
        if parsed is not None:
            return parsed

        # Stage 3: one repair pass
        try:
            repair_prompt = (
                f"下面这段 JSON 校验失败（错误：{err}）。请修正并仅返回合法 JSON：\n{raw_text}"
            )
            async with self._semaphore:
                resp = await client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": repair_prompt}],
                    temperature=0.0,
                    max_tokens=900,
                )
            repaired_text = (resp.choices[0].message.content or "").strip()
            parsed2, _ = self._parse_json_to_model(repaired_text, schema)
            if parsed2 is not None:
                return parsed2
        except Exception as exc:
            logger.warning("JSON repair retry failed: %s", exc)

        # Stage 4: safe fallback
        logger.warning("Falling back to default structured output for %s", schema.__name__)
        return fallback

    @staticmethod
    def _parse_json_to_model(raw: str, schema: type[T]) -> tuple[T | None, str]:
        if not raw:
            return None, "empty response"
        # Strip ```json ... ``` fences if present
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
        candidate = match.group(1) if match else raw
        if not candidate.startswith("{"):
            brace_start = candidate.find("{")
            brace_end = candidate.rfind("}")
            if brace_start != -1 and brace_end > brace_start:
                candidate = candidate[brace_start : brace_end + 1]
        try:
            data = json.loads(candidate)
            return schema.model_validate(data), ""
        except (json.JSONDecodeError, ValidationError) as exc:
            return None, str(exc)


llm_gateway = LLMGateway()
