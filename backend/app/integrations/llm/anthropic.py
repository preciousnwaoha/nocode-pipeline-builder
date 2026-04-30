from __future__ import annotations

from app.core.config import settings
from app.integrations.llm.base import (
    BaseLLMProvider,
    LLMRequest,
    LLMResponse,
    LLMUsage,
    ModelCapabilities,
    ModelConfig,
    ProviderConfig,
)

# Anthropic's default temperature is 1.0.
_DEFAULT_TEMP = 1.0

# Anthropic requires an explicit max_tokens; use this when the caller omits it.
_DEFAULT_MAX_TOKENS = 1024

ANTHROPIC_PROVIDER_CONFIG = ProviderConfig(
    name="anthropic",
    display_name="Anthropic",
    api_key_env_var="ANTHROPIC_API_KEY",
    models=[
        ModelConfig(
            api_id="claude-opus-4-7",
            display_name="claude-opus-4-7",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            api_id="claude-sonnet-4-6",
            display_name="claude-sonnet-4-6",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
        ModelConfig(
            # Haiku 4.5 requires the full versioned API ID.
            api_id="claude-haiku-4-5-20251001",
            display_name="claude-haiku-4-5",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=_DEFAULT_TEMP,
        ),
    ],
)

_PROVIDER_TIMEOUT = 60.0  # seconds


class AnthropicProvider(BaseLLMProvider):
    def __init__(self) -> None:
        super().__init__(ANTHROPIC_PROVIDER_CONFIG)
        self._client = None  # Lazy — created on first call

    def _get_client(self):
        if not settings.anthropic_api_key:
            raise RuntimeError(
                "Anthropic API key is not configured. "
                "Set the ANTHROPIC_API_KEY environment variable."
            )
        if self._client is None:
            from anthropic import AsyncAnthropic
            self._client = AsyncAnthropic(
                api_key=settings.anthropic_api_key,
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
        max_tokens = request.max_tokens or (
            model_cfg.max_output_tokens if model_cfg else None
        ) or _DEFAULT_MAX_TOKENS  # Anthropic requires max_tokens

        kwargs: dict = {
            "model": model_cfg.api_id if model_cfg else request.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": request.prompt}],
        }
        # Anthropic takes system as a top-level param, not inside messages.
        if request.system:
            kwargs["system"] = request.system

        try:
            message = await client.messages.create(**kwargs)
        except Exception as exc:
            raise RuntimeError(f"Anthropic request failed: {exc}") from exc

        if not message.content:
            raise RuntimeError("Anthropic returned an empty content list.")

        content = message.content[0].text
        return LLMResponse(
            content=content,
            model=message.model,
            usage=LLMUsage(
                input_tokens=message.usage.input_tokens,
                output_tokens=message.usage.output_tokens,
            ),
        )
