"""
Gemini provider integration.

Uses the google-genai SDK (google-genai>=1.0).
- Sync init: genai.Client(api_key=...)
- Async calls: client.aio.models.generate_content / generate_content_stream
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

_DEFAULT_TEMP = 0.1
_DEFAULT_MAX_TOKENS = 8192

GEMINI_PROVIDER_CONFIG = ProviderConfig(
    name="gemini",
    display_name="Gemini",
    api_key_env_var="GEMINI_API_KEY",
    models=[
        ModelConfig(
            api_id="gemini-2.5-flash",
            display_name="gemini-2.5-flash",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="gemini-2.0-flash",
            display_name="gemini-2.0-flash",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="gemini-1.5-flash",
            display_name="gemini-1.5-flash",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
    ],
)

_PROVIDER_TIMEOUT = 60.0


class GeminiProvider(BaseLLMProvider):
    def __init__(self) -> None:
        super().__init__(GEMINI_PROVIDER_CONFIG)
        self._client = None  # Lazy — created on first call

    def _get_client(self):
        if not settings.gemini_api_key:
            raise RuntimeError(
                "Gemini API key is not configured. "
                "Set the GEMINI_API_KEY environment variable."
            )
        if self._client is None:
            from google import genai
            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client

    def _build_request_parts(self, request: LLMRequest):
        """Resolve model ID, temperature, max_tokens, contents, and config dict."""
        from google.genai import types

        model_cfg = next(
            (m for m in self._config.models if m.display_name == request.model),
            None,
        )
        temperature = request.temperature if request.temperature is not None else (
            model_cfg.default_temperature if model_cfg else _DEFAULT_TEMP
        )
        max_tokens = request.max_tokens or (
            model_cfg.max_output_tokens if model_cfg else None
        ) or _DEFAULT_MAX_TOKENS

        # No trailing comma — must be a str, not a tuple
        model_id = model_cfg.api_id if model_cfg else request.model

        contents = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=request.prompt)],
            )
        ]

        config_kwargs: dict = {
            "max_output_tokens": max_tokens,
            "temperature": temperature,
        }
        if request.system:
            config_kwargs["system_instruction"] = request.system

        config = types.GenerateContentConfig(**config_kwargs)
        return model_id, contents, config

    async def complete(self, request: LLMRequest) -> LLMResponse:
        client = self._get_client()
        model_id, contents, config = self._build_request_parts(request)

        try:
            # .aio is the async namespace in google-genai ≥1.0
            response = await client.aio.models.generate_content(
                model=model_id,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            raise RuntimeError(f"Gemini request failed: {exc}") from exc

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        return LLMResponse(
            model=model_id,
            content=response.text,
            usage=LLMUsage(
                # https://ai.google.dev/api/generate-content#UsageMetadata
                input_tokens=response.usage_metadata.prompt_token_count or 0,
                output_tokens=response.usage_metadata.candidates_token_count or 0,
            ),
        )

    async def stream_complete(
        self, request: LLMRequest
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        client = self._get_client()
        model_id, contents, config = self._build_request_parts(request)

        try:
            # generate_content_stream returns an async iterable of chunks
            async for chunk in await client.aio.models.generate_content_stream(
                model=model_id,
                contents=contents,
                config=config,
            ):
                if chunk.text:
                    yield LLMStreamChunk(token=chunk.text)
        except Exception as exc:
            raise RuntimeError(f"Gemini stream failed: {exc}") from exc

        # Emit final chunk — usage is on the last chunk's usage_metadata
        # (accumulated across all chunks by the SDK)
        yield LLMStreamChunk(
            token="",
            is_final=True,
            usage=LLMUsage(input_tokens=0, output_tokens=0),  # best-effort; SDK may not expose total here
        )
