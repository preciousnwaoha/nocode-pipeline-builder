"""
Tests for the LLM executor and provider layer.

All unit tests use AsyncMock to patch provider.complete() — no real API keys needed.
Provider configs and routing are tested without making any network calls.

The integration test at the bottom is skipped unless OPENAI_API_KEY is set in the
environment. Run it manually to verify end-to-end OpenAI connectivity.
"""

import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.integrations.llm.base import (
    LLMRequest,
    LLMResponse,
    LLMUsage,
    ModelCapabilities,
    ModelConfig,
    ProviderConfig,
)
from app.integrations.llm.router import get_all_provider_configs, get_provider_and_model
from app.integrations.llm.openai import OPENAI_PROVIDER_CONFIG
from app.integrations.llm.anthropic import ANTHROPIC_PROVIDER_CONFIG


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_llm_response():
    return LLMResponse(
        content="This is a mocked LLM response.",
        model="gpt-4o",
        usage=LLMUsage(input_tokens=15, output_tokens=8),
    )


@pytest.fixture
def mock_model_config():
    return ModelConfig(
        api_id="gpt-4o",
        display_name="gpt-4o",
        capabilities=ModelCapabilities(chat=True),
        default_temperature=0.1,
    )


# ---------------------------------------------------------------------------
# Provider routing
# ---------------------------------------------------------------------------


def test_gpt4o_routes_to_openai():
    provider, model_cfg = get_provider_and_model("gpt-4o")
    assert provider.config.name == "openai"
    assert model_cfg.display_name == "gpt-4o"


def test_gpt4o_mini_routes_to_openai():
    provider, model_cfg = get_provider_and_model("gpt-4o-mini")
    assert provider.config.name == "openai"
    assert model_cfg.display_name == "gpt-4o-mini"


def test_claude_sonnet_routes_to_anthropic():
    provider, model_cfg = get_provider_and_model("claude-sonnet-4-6")
    assert provider.config.name == "anthropic"
    assert model_cfg.api_id == "claude-sonnet-4-6"


def test_claude_haiku_routes_to_anthropic():
    provider, model_cfg = get_provider_and_model("claude-haiku-4-5")
    assert provider.config.name == "anthropic"
    assert model_cfg.api_id == "claude-haiku-4-5-20251001"


def test_claude_opus_routes_to_anthropic():
    provider, model_cfg = get_provider_and_model("claude-opus-4-7")
    assert provider.config.name == "anthropic"
    assert model_cfg.api_id == "claude-opus-4-7"


def test_unknown_model_raises_value_error():
    with pytest.raises(ValueError, match="no-such-model"):
        get_provider_and_model("no-such-model")


def test_unknown_model_error_lists_available_models():
    with pytest.raises(ValueError) as exc_info:
        get_provider_and_model("unknown-model-xyz")
    assert "gpt-4o" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Provider configs
# ---------------------------------------------------------------------------


def test_get_all_provider_configs_returns_both_providers():
    configs = get_all_provider_configs()
    names = [c.name for c in configs]
    assert "openai" in names
    assert "anthropic" in names


def test_openai_config_has_current_models():
    model_names = [m.display_name for m in OPENAI_PROVIDER_CONFIG.models]
    assert "gpt-4o" in model_names
    assert "gpt-4o-mini" in model_names
    assert "gpt-4.1" in model_names
    assert "gpt-4.1-mini" in model_names


def test_anthropic_config_has_current_models():
    model_names = [m.display_name for m in ANTHROPIC_PROVIDER_CONFIG.models]
    assert "claude-sonnet-4-6" in model_names
    assert "claude-opus-4-7" in model_names
    assert "claude-haiku-4-5" in model_names


def test_all_listed_models_support_chat():
    for config in get_all_provider_configs():
        for model in config.models:
            assert model.capabilities.chat is True, (
                f"{config.name}/{model.display_name} should support chat"
            )


# ---------------------------------------------------------------------------
# OpenAI provider uses api_id, not display_name, in the API call
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_openai_sends_api_id_not_display_name():
    """
    When a ModelConfig has display_name != api_id, the HTTP call to OpenAI
    must use api_id. This guards against the bug of sending the user-facing
    label as the model parameter.
    """
    from app.integrations.llm.openai import OpenAIProvider

    provider = OpenAIProvider()

    # Inject a config where display_name and api_id are intentionally different.
    provider._config = ProviderConfig(
        name="openai",
        display_name="OpenAI",
        api_key_env_var="OPENAI_API_KEY",
        models=[
            ModelConfig(
                api_id="the-real-api-id",
                display_name="user-facing-label",
                capabilities=ModelCapabilities(chat=True),
                default_temperature=0.1,
            ),
        ],
    )

    mock_usage = MagicMock(prompt_tokens=5, completion_tokens=3)
    mock_choice = MagicMock()
    mock_choice.message.content = "ok"
    mock_completion = MagicMock(choices=[mock_choice], model="the-real-api-id", usage=mock_usage)

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_completion)
    provider._client = mock_client

    with patch("app.integrations.llm.openai.settings") as mock_settings:
        mock_settings.openai_api_key = "test-key"
        await provider.complete(LLMRequest(
            model="user-facing-label",
            system="",
            prompt="hello",
        ))

    call_kwargs = mock_client.chat.completions.create.call_args[1]
    assert call_kwargs["model"] == "the-real-api-id", (
        "Provider must send api_id to OpenAI, not the frontend display_name"
    )


# ---------------------------------------------------------------------------
# Missing API key — fails at call time, not at import/startup
# ---------------------------------------------------------------------------


def test_openai_missing_key_raises_at_call_time_not_startup():
    """Server must start even without an OpenAI key; error appears when you try to call."""
    from app.integrations.llm.openai import OpenAIProvider
    provider = OpenAIProvider()
    with patch("app.integrations.llm.openai.settings") as mock_settings:
        mock_settings.openai_api_key = None
        with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
            import asyncio
            asyncio.run(provider.complete(LLMRequest(
                model="gpt-4o", system="", prompt="hello"
            )))


def test_anthropic_missing_key_raises_at_call_time_not_startup():
    from app.integrations.llm.anthropic import AnthropicProvider
    provider = AnthropicProvider()
    with patch("app.integrations.llm.anthropic.settings") as mock_settings:
        mock_settings.anthropic_api_key = None
        with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
            import asyncio
            asyncio.run(provider.complete(LLMRequest(
                model="claude-sonnet-4-6", system="", prompt="hello"
            )))


# ---------------------------------------------------------------------------
# LLM executor — unit tests with mocked provider
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_llm_executor_passes_correct_fields_to_provider(mock_llm_response, mock_model_config):
    from app.domain.nodes.executors.llm import LLMExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(return_value=mock_llm_response)

    with patch(
        "app.domain.nodes.executors.llm.get_provider_and_model",
        return_value=(mock_provider, mock_model_config),
    ):
        ctx = NodeExecutionContext(
            run_id="test-run",
            node_id="llm_0",
            node_type="llm",
            config={},
            resolved_inputs={
                "model": "gpt-4o",
                "system": "You are helpful",
                "prompt": "Summarize this: Hello world",
            },
        )
        executor = LLMExecutor()
        result = await executor.execute(ctx)

    mock_provider.complete.assert_called_once()
    call_args: LLMRequest = mock_provider.complete.call_args[0][0]
    assert call_args.model == "gpt-4o"
    assert call_args.system == "You are helpful"
    assert call_args.prompt == "Summarize this: Hello world"


@pytest.mark.asyncio
async def test_llm_executor_returns_response_field(mock_llm_response, mock_model_config):
    from app.domain.nodes.executors.llm import LLMExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(return_value=mock_llm_response)

    with patch(
        "app.domain.nodes.executors.llm.get_provider_and_model",
        return_value=(mock_provider, mock_model_config),
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="llm_0", node_type="llm", config={},
            resolved_inputs={"model": "gpt-4o", "system": "", "prompt": "hi"},
        )
        result = await LLMExecutor().execute(ctx)

    assert result["response"] == "This is a mocked LLM response."
    assert result["usage_input_tokens"] == 15
    assert result["usage_output_tokens"] == 8
    assert result["cost_estimate"] is not None
    assert result["_meta_model"] == "gpt-4o"


@pytest.mark.asyncio
async def test_llm_executor_passes_temperature_and_max_tokens(mock_llm_response, mock_model_config):
    from app.domain.nodes.executors.llm import LLMExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(return_value=mock_llm_response)

    with patch(
        "app.domain.nodes.executors.llm.get_provider_and_model",
        return_value=(mock_provider, mock_model_config),
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="llm_0", node_type="llm", config={},
            resolved_inputs={
                "model": "gpt-4o", "system": "", "prompt": "hi",
                "temperature": "0.3", "maxTokens": "512",
            },
        )
        await LLMExecutor().execute(ctx)

    req: LLMRequest = mock_provider.complete.call_args[0][0]
    assert req.temperature == pytest.approx(0.3)
    assert req.max_tokens == 512


@pytest.mark.asyncio
async def test_llm_executor_falls_back_to_model_defaults_when_optional_fields_absent(
    mock_llm_response, mock_model_config
):
    from app.domain.nodes.executors.llm import LLMExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(return_value=mock_llm_response)

    with patch(
        "app.domain.nodes.executors.llm.get_provider_and_model",
        return_value=(mock_provider, mock_model_config),
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="llm_0", node_type="llm", config={},
            resolved_inputs={"model": "gpt-4o", "system": "", "prompt": "hi"},
        )
        await LLMExecutor().execute(ctx)

    req: LLMRequest = mock_provider.complete.call_args[0][0]
    assert req.temperature is None   # executor leaves None; provider uses model default
    assert req.max_tokens is None


@pytest.mark.asyncio
async def test_llm_executor_rejects_empty_prompt_after_resolution(mock_model_config):
    """
    If variable resolution produces an empty string for the prompt,
    the executor must raise ValueError before calling the provider.
    """
    from app.domain.nodes.executors.llm import LLMExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock()

    with patch(
        "app.domain.nodes.executors.llm.get_provider_and_model",
        return_value=(mock_provider, mock_model_config),
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="llm_0", node_type="llm", config={},
            resolved_inputs={"model": "gpt-4o", "system": "", "prompt": ""},
        )
        with pytest.raises(ValueError, match="empty"):
            await LLMExecutor().execute(ctx)

    mock_provider.complete.assert_not_called()


@pytest.mark.asyncio
async def test_llm_executor_propagates_provider_error(mock_llm_response, mock_model_config):
    """Provider RuntimeErrors (network failure, bad key, etc.) bubble up unchanged."""
    from app.domain.nodes.executors.llm import LLMExecutor
    from app.domain.execution.context import NodeExecutionContext

    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(
        side_effect=RuntimeError("OpenAI request failed: connection reset")
    )

    with patch(
        "app.domain.nodes.executors.llm.get_provider_and_model",
        return_value=(mock_provider, mock_model_config),
    ):
        ctx = NodeExecutionContext(
            run_id="r", node_id="llm_0", node_type="llm", config={},
            resolved_inputs={"model": "gpt-4o", "system": "", "prompt": "hi"},
        )
        with pytest.raises(RuntimeError, match="OpenAI request failed"):
            await LLMExecutor().execute(ctx)


# ---------------------------------------------------------------------------
# Full pipeline run: input → llm (mocked) → output
# ---------------------------------------------------------------------------


def test_full_pipeline_with_mocked_llm(client, mock_llm_response, mock_model_config):
    """The canonical test-sample pipeline should succeed end-to-end."""
    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(return_value=mock_llm_response)
    mock_provider.config.name = "openai"

    with patch(
        "app.domain.nodes.executors.llm.get_provider_and_model",
        return_value=(mock_provider, mock_model_config),
    ):
        payload = {
            "nodes": [
                {
                    "id": "input_0",
                    "type": "default",
                    "data": {
                        "nodeType": "input",
                        "inputType": "Text Field",
                        "text": "Hello world",
                    },
                },
                {
                    "id": "llm_0",
                    "type": "default",
                    "data": {
                        "nodeType": "llm",
                        "system": "You are helpful",
                        "prompt": "Summarize this: {{ input_0.text }}",
                        "model": "gpt-4o",
                    },
                },
                {
                    "id": "output_0",
                    "type": "default",
                    "data": {
                        "nodeType": "output",
                        "outputValue": "{{ llm_0.response }}",
                        "outputType": "Text",
                    },
                },
            ],
            "edges": [
                {"source": "input_0", "target": "llm_0"},
                {"source": "llm_0", "target": "output_0"},
            ],
        }
        response = client.post("/workflows/run", json=payload)

    body = response.json()
    assert body["is_success"] is True, f"Expected success but got: {body['error']}"

    req: LLMRequest = mock_provider.complete.call_args[0][0]
    assert req.prompt == "Summarize this: Hello world"
    assert body["final_outputs"]["output_0"]["value"] == "This is a mocked LLM response."


# ---------------------------------------------------------------------------
# Integration test — skipped unless OPENAI_API_KEY is present
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set — skipping real OpenAI integration test",
)
@pytest.mark.asyncio
async def test_integration_real_openai_chat_completion():
    """
    End-to-end smoke test against the live OpenAI API.
    Uses gpt-4o-mini (cheapest model) with a deterministic prompt.
    Run manually: OPENAI_API_KEY=sk-... pytest tests/test_llm_executor.py -k integration -v
    """
    from app.integrations.llm.openai import OpenAIProvider

    provider = OpenAIProvider()
    response = await provider.complete(LLMRequest(
        model="gpt-4o-mini",
        system="You are a test assistant. Follow instructions exactly.",
        prompt="Reply with only the single word: pong",
        temperature=0.0,
        max_tokens=10,
    ))
    assert response.content.strip(), "Expected non-empty response from OpenAI"
    assert response.usage.output_tokens > 0
    assert response.model  # provider echoes back the resolved model ID
