"""
OpenRouter provider integration.

OpenRouter exposes an OpenAI-compatible API at https://openrouter.ai/api/v1,
so we reuse the openai SDK with a custom base_url. Usage fields are identical
(prompt_tokens / completion_tokens). Streaming works the same way.

Models are prefixed "or/" in display names to distinguish them from native
provider models in the dropdown (e.g. "or/claude-3.5-sonnet" vs "claude-sonnet-4-6").
"""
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

_DEFAULT_TEMP = 0.7
_PROVIDER_TIMEOUT = 60.0

OPENROUTER_PROVIDER_CONFIG = ProviderConfig(
    name="openrouter",
    display_name="OpenRouter",
    api_key_env_var="OPENROUTER_API_KEY",
    models=[
        ModelConfig(
            api_id="anthropic/claude-3.5-sonnet",
            display_name="or/claude-3.5-sonnet",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="google/gemini-2.0-flash-exp:free",
            display_name="or/gemini-2.0-flash",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="meta-llama/llama-3.3-70b-instruct",
            display_name="or/llama-3.3-70b",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="deepseek/deepseek-r1",
            display_name="or/deepseek-r1",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="mistralai/mistral-small-3.1-24b-instruct",
            display_name="or/mistral-small",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
    ],
)


class OpenRouterProvider(BaseLLMProvider):
    def __init__(self) -> None:
        super().__init__(OPENROUTER_PROVIDER_CONFIG)
        self._client = None  # Lazy — created on first call

    def _get_client(self):
        if not settings.openrouter_api_key:
            raise RuntimeError(
                "OpenRouter API key is not configured. "
                "Set the OPENROUTER_API_KEY environment variable."
            )
        if self._client is None:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(
                api_key=settings.openrouter_api_key,
                base_url="https://openrouter.ai/api/v1",
                default_headers={
                    "HTTP-Referer": "https://github.com/nocode-pipeline-builder",
                    "X-Title": "NoCode Pipeline Builder",
                },
                timeout=_PROVIDER_TIMEOUT,
            )
        return self._client

    def _build_kwargs(self, request: LLMRequest) -> dict:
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
            kwargs["max_tokens"] = max_tokens  # OpenRouter uses max_tokens not max_completion_tokens
        return kwargs

    async def complete(self, request: LLMRequest) -> LLMResponse:
        client = self._get_client()
        kwargs = self._build_kwargs(request)

        try:
            completion = await client.chat.completions.create(**kwargs)
        except Exception as exc:
            raise RuntimeError(f"OpenRouter request failed: {exc}") from exc

        if not completion.choices:
            raise RuntimeError("OpenRouter returned an empty choices list.")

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

    async def stream_complete(
        self, request: LLMRequest
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        client = self._get_client()
        kwargs = self._build_kwargs(request)
        kwargs["stream_options"] = {"include_usage": True}

        try:
            stream = await client.chat.completions.create(**kwargs, stream=True)
        except Exception as exc:
            raise RuntimeError(f"OpenRouter stream failed: {exc}") from exc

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
