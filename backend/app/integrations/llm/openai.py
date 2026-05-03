from __future__ import annotations

from typing import AsyncGenerator

from app.core.config import settings
from app.integrations.llm.base import (
    BaseLLMProvider,
    LLMRequest,
    LLMResponse,
    LLMStreamChunk,
    LLMUsage,
    ModelCapabilities,
    ModelConfig,
    ProviderConfig,
)

# Default temperature from OpenAI best-practices guidance.
_DEFAULT_TEMP = 0.1

OPENAI_PROVIDER_CONFIG = ProviderConfig(
    name="openai",
    display_name="OpenAI",
    api_key_env_var="OPENAI_API_KEY",
    models=[
        ModelConfig(
            api_id="gpt-4o",
            display_name="gpt-4o",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="gpt-4o-mini",
            display_name="gpt-4o-mini",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="gpt-4.1",
            display_name="gpt-4.1",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="gpt-4.1-mini",
            display_name="gpt-4.1-mini",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
    ],
)

_PROVIDER_TIMEOUT = 60.0  # seconds


class OpenAIProvider(BaseLLMProvider):
    def __init__(self) -> None:
        super().__init__(OPENAI_PROVIDER_CONFIG)
        self._client = None  # Lazy — created on first call

    def _get_client(self):
        if not settings.openai_api_key:
            raise RuntimeError(
                "OpenAI API key is not configured. "
                "Set the OPENAI_API_KEY environment variable."
            )
        if self._client is None:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(
                api_key=settings.openai_api_key,
                timeout=_PROVIDER_TIMEOUT,
            )
        return self._client

    async def complete(self, request: LLMRequest) -> LLMResponse:
        client = self._get_client()

        model_cfg = next(
            (m for m in self._config.models if m.display_name == request.model),
            None,
        )
        temperature = request.temperature if request.temperature is not None else (
            model_cfg.default_temperature if model_cfg else _DEFAULT_TEMP
        )
        max_tokens = request.max_tokens or (model_cfg.max_output_tokens if model_cfg else None)

        messages = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.append({"role": "user", "content": request.prompt})

        kwargs: dict = {
            "model": model_cfg.api_id if model_cfg else request.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_completion_tokens"] = max_tokens

        try:
            completion = await client.chat.completions.create(**kwargs)
        except Exception as exc:
            raise RuntimeError(f"OpenAI request failed: {exc}") from exc

        if not completion.choices:
            raise RuntimeError("OpenAI returned an empty choices list.")

        content = completion.choices[0].message.content or ""
        usage = completion.usage
        return LLMResponse(
            content=content,
            model=completion.model,
            usage=LLMUsage(
                input_tokens=usage.prompt_tokens if usage else 0,
                output_tokens=usage.completion_tokens if usage else 0,
            ),
        )

    def _build_kwargs(self, request: LLMRequest) -> dict:
        """Shared kwargs builder for complete() and stream_complete()."""
        model_cfg = next(
            (m for m in self._config.models if m.display_name == request.model),
            None,
        )
        temperature = request.temperature if request.temperature is not None else (
            model_cfg.default_temperature if model_cfg else _DEFAULT_TEMP
        )
        max_tokens = request.max_tokens or (model_cfg.max_output_tokens if model_cfg else None)

        messages = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.append({"role": "user", "content": request.prompt})

        kwargs: dict = {
            "model": model_cfg.api_id if model_cfg else request.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_completion_tokens"] = max_tokens
        return kwargs

    async def stream_complete(
        self, request: LLMRequest
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        client = self._get_client()
        kwargs = self._build_kwargs(request)
        # stream_options requests usage in the final SSE chunk
        kwargs["stream_options"] = {"include_usage": True}

        try:
            stream = await client.chat.completions.create(**kwargs, stream=True)
        except Exception as exc:
            raise RuntimeError(f"OpenAI stream failed: {exc}") from exc

        input_tokens = 0
        output_tokens = 0
        async for chunk in stream:
            if chunk.usage:
                input_tokens = chunk.usage.prompt_tokens or 0
                output_tokens = chunk.usage.completion_tokens or 0
            if chunk.choices and chunk.choices[0].delta.content:
                yield LLMStreamChunk(token=chunk.choices[0].delta.content)

        yield LLMStreamChunk(
            token="",
            is_final=True,
            usage=LLMUsage(input_tokens=input_tokens, output_tokens=output_tokens),
        )
