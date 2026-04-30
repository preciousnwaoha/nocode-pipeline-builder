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

OPENAI_PROVIDER_CONFIG = ProviderConfig(
    name="openai",
    display_name="OpenAI",
    api_key_env_var="OPENAI_API_KEY",
    models=[
        ModelConfig(
            api_id="gpt-4",
            display_name="gpt-4",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=0.7,
        ),
        ModelConfig(
            api_id="gpt-3.5-turbo",
            display_name="gpt-3.5-turbo",
            capabilities=ModelCapabilities(chat=True),
            default_temperature=0.7,
        ),
    ],
)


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
            self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        return self._client

    async def complete(self, request: LLMRequest) -> LLMResponse:
        client = self._get_client()

        # Find the ModelConfig for this model to use its defaults
        model_cfg = next(
            (m for m in self._config.models if m.display_name == request.model),
            None,
        )
        temperature = request.temperature if request.temperature is not None else (
            model_cfg.default_temperature if model_cfg else 0.7
        )
        max_tokens = request.max_tokens or (model_cfg.max_output_tokens if model_cfg else None)

        messages = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.append({"role": "user", "content": request.prompt})

        kwargs = {
            "model": model_cfg.api_id if model_cfg else request.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens

        completion = await client.chat.completions.create(**kwargs)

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
