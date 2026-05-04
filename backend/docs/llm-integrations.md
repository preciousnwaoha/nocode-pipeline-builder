# LLM Integrations — Developer Guide

This document explains how the LLM provider layer works and how to add a new provider or model.

---

## Overview

The LLM integration layer lives in `backend/app/integrations/llm/`. Its job is to let the rest of the codebase call any AI model through one consistent interface, regardless of which company made it or which SDK it uses.

```
app/integrations/llm/
  base.py         # shared contracts (data types + abstract interface)
  router.py       # maps model names → provider instances
  openai.py       # OpenAI implementation
  anthropic.py    # Anthropic implementation
  gemini.py       # Google Gemini implementation
  openrouter.py   # OpenRouter implementation (proxies 100+ models)
  pricing.py      # cost estimation helpers
```

---

## How a request flows through the system

When a user runs a workflow containing an LLM node, this is what happens:

```
LLM node executor
  → builds an LLMRequest (model name, system prompt, user prompt, temperature)
  → calls get_provider_and_model(model_display_name) from router.py
  → router returns (provider_instance, ModelConfig)
  → calls provider.complete(request)  or  provider.stream_complete(request)
  → provider calls its SDK, normalises the response
  → returns LLMResponse (content, model, token usage)
  → executor writes to node outputs: {response, model, provider, token_usage, cost_estimate}
```

Nothing outside `integrations/llm/` knows which SDK was used. The executor only sees `LLMRequest` in and `LLMResponse` out.

---

## The contracts (`base.py`)

Everything is built around these types. You do not need to change them to add a new provider.

### `LLMRequest`

The normalised input sent to every provider:

```python
@dataclass
class LLMRequest:
    model: str              # frontend display name, e.g. "gpt-4o" or "claude-sonnet-4-6"
    system: str             # system prompt (empty string if unused)
    prompt: str             # user prompt (variable references already resolved)
    temperature: float | None    # None → use model default
    max_tokens: int | None       # None → use model default
```

### `LLMResponse`

The normalised output from every provider:

```python
@dataclass
class LLMResponse:
    content: str            # the text the model generated
    model: str              # actual API model ID used (may differ from display name)
    usage: LLMUsage         # input_tokens, output_tokens
```

### `LLMStreamChunk`

One fragment from a streaming completion:

```python
@dataclass
class LLMStreamChunk:
    token: str              # the text fragment
    is_final: bool          # True on the last chunk
    usage: LLMUsage | None  # populated on the final chunk only
```

### `ModelConfig` and `ProviderConfig`

These describe what a provider offers at configuration time, before any API call is made:

```python
@dataclass
class ModelConfig:
    api_id: str             # ID sent to the provider's API ("gpt-4o")
    display_name: str       # shown in the frontend dropdown ("gpt-4o")
    capabilities: ModelCapabilities
    default_temperature: float
    max_output_tokens: int | None

@dataclass
class ProviderConfig:
    name: str               # stable identifier ("openai")
    display_name: str       # shown in UI ("OpenAI")
    models: list[ModelConfig]
    api_key_env_var: str    # "OPENAI_API_KEY"
```

### `BaseLLMProvider`

Every provider must implement this abstract class:

```python
class BaseLLMProvider(ABC):
    async def complete(self, request: LLMRequest) -> LLMResponse: ...
    async def stream_complete(self, request: LLMRequest) -> AsyncGenerator[LLMStreamChunk, None]: ...
```

`stream_complete` has a default implementation that calls `complete()` and yields the full result as a single chunk — so if your provider does not support streaming, you only need to implement `complete()`.

---

## The router (`router.py`)

The router builds a lookup table from every model's `display_name` to the provider instance and `ModelConfig` that handle it:

```python
_REGISTERED_PROVIDERS = [
    (OpenAIProvider(), OPENAI_PROVIDER_CONFIG),
    (AnthropicProvider(), ANTHROPIC_PROVIDER_CONFIG),
    (GeminiProvider(), GEMINI_PROVIDER_CONFIG),
    (OpenRouterProvider(), OPENROUTER_PROVIDER_CONFIG),
]

# Built once at import time: display_name → (provider, ModelConfig)
_MODEL_LOOKUP = {
    model.display_name: (provider, model)
    for provider, config in _REGISTERED_PROVIDERS
    for model in config.models
}
```

`get_provider_and_model("gpt-4o")` returns `(OpenAIProvider instance, ModelConfig for gpt-4o)`.

Model display names must be globally unique across all providers. If two providers list a model with the same display name, the first one registered wins.

---

## How existing providers are implemented

Each provider file follows the same pattern:

1. Define a `ProviderConfig` with all supported models.
2. Implement `BaseLLMProvider.complete()` using the provider's SDK.
3. Optionally override `stream_complete()` for real token streaming.

Here is the structure for OpenAI (`openai.py`):

```python
OPENAI_PROVIDER_CONFIG = ProviderConfig(
    name="openai",
    display_name="OpenAI",
    api_key_env_var="OPENAI_API_KEY",
    models=[
        ModelConfig(api_id="gpt-4o", display_name="gpt-4o", capabilities=ModelCapabilities(chat=True), ...),
        ModelConfig(api_id="gpt-4o-mini", display_name="gpt-4o-mini", ...),
    ],
)

class OpenAIProvider(BaseLLMProvider):
    def __init__(self):
        super().__init__(OPENAI_PROVIDER_CONFIG)
        self._client = None  # SDK client created lazily on first call

    def _get_client(self):
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        if self._client is None:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=60.0)
        return self._client

    async def complete(self, request: LLMRequest) -> LLMResponse:
        client = self._get_client()
        # ... build API call, call SDK, return LLMResponse
```

OpenRouter (`openrouter.py`) is notable: it uses the OpenAI SDK with a custom `base_url` pointing at OpenRouter's API. This lets it support dozens of models through one adapter.

---

## How streaming works

Streaming is implemented at two levels:

**Provider level** — `stream_complete()` is an `AsyncGenerator` that yields `LLMStreamChunk` objects. Each chunk has a `token` (the text fragment) and `is_final=True` on the last chunk, which also carries the final `LLMUsage`.

**API level** — the `/run` endpoint uses SSE (Server-Sent Events). The execution engine calls `stream_complete()` on the provider and forwards each chunk to the frontend as it arrives. The frontend renders tokens progressively.

If a provider does not support streaming, the default `stream_complete()` implementation in `BaseLLMProvider` calls `complete()` and yields the full response as one final chunk. The frontend still works correctly — it just shows the full response at once instead of token by token.

---

## Adding a new model to an existing provider

Edit the provider file and add a `ModelConfig` to the `ProviderConfig.models` list.

Example — adding `gpt-4.1-nano` to OpenAI:

```python
# In openai.py, inside OPENAI_PROVIDER_CONFIG.models:
ModelConfig(
    api_id="gpt-4.1-nano",
    display_name="gpt-4.1-nano",
    capabilities=ModelCapabilities(chat=True),
    default_temperature=0.1,
),
```

Then add the model to the frontend dropdown in `frontend/src/nodeConfigs/llmNode.config.js`. The display name must match exactly.

That is all. No executor changes are needed.

---

## Adding a new provider

Follow these steps to add a provider from scratch:

### Step 1 — Create `backend/app/integrations/llm/myprovider.py`

```python
from app.core.config import settings
from app.integrations.llm.base import (
    BaseLLMProvider, LLMRequest, LLMResponse, LLMStreamChunk, LLMUsage,
    ModelCapabilities, ModelConfig, ProviderConfig,
)

MYPROVIDER_CONFIG = ProviderConfig(
    name="myprovider",                      # stable internal identifier
    display_name="My Provider",             # shown in UI / docs
    api_key_env_var="MYPROVIDER_API_KEY",   # env var name
    models=[
        ModelConfig(
            api_id="my-model-v1",           # ID sent to the API
            display_name="my-model-v1",     # shown in frontend dropdown
            capabilities=ModelCapabilities(chat=True),
            default_temperature=0.7,
        ),
    ],
)


class MyProvider(BaseLLMProvider):
    def __init__(self):
        super().__init__(MYPROVIDER_CONFIG)
        self._client = None

    def _get_client(self):
        api_key = settings.myprovider_api_key   # add this field to config.py
        if not api_key:
            raise RuntimeError("MYPROVIDER_API_KEY is not set.")
        if self._client is None:
            import myprovider_sdk
            self._client = myprovider_sdk.Client(api_key=api_key)
        return self._client

    async def complete(self, request: LLMRequest) -> LLMResponse:
        client = self._get_client()

        # Translate LLMRequest → your SDK's format
        response = await client.chat(
            model=request.model,
            messages=[
                {"role": "system", "content": request.system},
                {"role": "user", "content": request.prompt},
            ],
            temperature=request.temperature or 0.7,
        )

        # Translate SDK response → LLMResponse
        return LLMResponse(
            content=response.text,
            model=response.model_id,
            usage=LLMUsage(
                input_tokens=response.usage.input,
                output_tokens=response.usage.output,
            ),
        )

    # Optional: override stream_complete() if the provider supports token streaming.
    # If not overridden, the base class calls complete() and yields one final chunk.
```

### Step 2 — Add API key to `backend/app/core/config.py`

```python
myprovider_api_key: Optional[str] = None
```

### Step 3 — Register in `backend/app/integrations/llm/router.py`

```python
from app.integrations.llm.myprovider import MYPROVIDER_CONFIG, MyProvider

_REGISTERED_PROVIDERS = [
    (OpenAIProvider(), OPENAI_PROVIDER_CONFIG),
    (AnthropicProvider(), ANTHROPIC_PROVIDER_CONFIG),
    (GeminiProvider(), GEMINI_PROVIDER_CONFIG),
    (OpenRouterProvider(), OPENROUTER_PROVIDER_CONFIG),
    (MyProvider(), MYPROVIDER_CONFIG),      # add here
]
```

### Step 4 — Add the model to the frontend

In `frontend/src/nodeConfigs/llmNode.config.js`, add the model `display_name` to the model options list. The name must match exactly.

### Step 5 — Document the environment variable

Add `MYPROVIDER_API_KEY` to `backend/docs/setup.md` under the LLM Providers table.

### Step 6 — Write a test

Add a test in `backend/tests/integrations/test_myprovider.py` that mocks the SDK and verifies:
- `complete()` returns an `LLMResponse` with the correct shape
- `stream_complete()` yields at least one chunk with `is_final=True`
- Missing API key raises `RuntimeError`

---

## Environment variables

| Variable | Provider |
|----------|---------|
| `OPENAI_API_KEY` | OpenAI |
| `ANTHROPIC_API_KEY` | Anthropic |
| `GEMINI_API_KEY` | Google Gemini |
| `OPENROUTER_API_KEY` | OpenRouter |

---

## Key files

| File | Role |
|------|------|
| `integrations/llm/base.py` | All shared data types and the abstract interface |
| `integrations/llm/router.py` | Model name → provider lookup; registration list |
| `integrations/llm/openai.py` | OpenAI implementation (reference implementation) |
| `integrations/llm/openrouter.py` | OpenRouter (shows how to reuse OpenAI SDK with a different base URL) |
| `domain/nodes/executors/llm.py` | The LLM node executor that calls this layer |
| `core/config.py` | Where API key env vars are declared |
