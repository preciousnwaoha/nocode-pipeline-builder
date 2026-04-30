"""
Tests for the LLM executor and provider layer.

All tests use AsyncMock to patch provider.complete() — no real API keys needed.
Provider configs and routing are tested without making any network calls.
"""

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
        model="gpt-4",
        usage=LLMUsage(input_tokens=15, output_tokens=8),
    )


@pytest.fixture
def mock_model_config():
    return ModelConfig(
        api_id="gpt-4",
        display_name="gpt-4",
        capabilities=ModelCapabilities(chat=True),
        default_temperature=0.7,
    )


# ---------------------------------------------------------------------------
# Provider routing
# ---------------------------------------------------------------------------


def test_gpt4_routes_to_openai():
    provider, model_cfg = get_provider_and_model("gpt-4")
    assert provider.config.name == "openai"
    assert model_cfg.display_name == "gpt-4"


def test_gpt35_routes_to_openai():
    provider, model_cfg = get_provider_and_model("gpt-3.5-turbo")
    assert provider.config.name == "openai"
    assert model_cfg.display_name == "gpt-3.5-turbo"


def test_claude3_routes_to_anthropic():
    provider, model_cfg = get_provider_and_model("claude-3")
    assert provider.config.name == "anthropic"
    assert model_cfg.api_id == "claude-3-opus-20240229"


def test_claude2_routes_to_anthropic():
    provider, model_cfg = get_provider_and_model("claude-2")
    assert provider.config.name == "anthropic"
    assert model_cfg.api_id == "claude-2.1"


def test_unknown_model_raises_value_error():
    with pytest.raises(ValueError, match="no-such-model"):
        get_provider_and_model("no-such-model")


def test_unknown_model_error_lists_available_models():
    with pytest.raises(ValueError) as exc_info:
        get_provider_and_model("unknown-model-xyz")
    assert "gpt-4" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Provider configs
# ---------------------------------------------------------------------------


def test_get_all_provider_configs_returns_both_providers():
    configs = get_all_provider_configs()
    names = [c.name for c in configs]
    assert "openai" in names
    assert "anthropic" in names


def test_openai_config_has_correct_models():
    model_names = [m.display_name for m in OPENAI_PROVIDER_CONFIG.models]
    assert "gpt-4" in model_names
    assert "gpt-3.5-turbo" in model_names


def test_anthropic_config_has_correct_models():
    model_names = [m.display_name for m in ANTHROPIC_PROVIDER_CONFIG.models]
    assert "claude-3" in model_names
    assert "claude-2" in model_names


def test_all_listed_models_support_chat():
    for config in get_all_provider_configs():
        for model in config.models:
            assert model.capabilities.chat is True, (
                f"{config.name}/{model.display_name} should support chat"
            )


# ---------------------------------------------------------------------------
# Missing API key — fails at call time, not at import/startup
# ---------------------------------------------------------------------------


def test_openai_missing_key_raises_at_call_time_not_startup():
    """Server must start even without an OpenAI key; error appears when you try to call."""
    from app.integrations.llm.openai import OpenAIProvider
    provider = OpenAIProvider()
    # Instantiation: fine
    with patch("app.integrations.llm.openai.settings") as mock_settings:
        mock_settings.openai_api_key = None
        with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
            import asyncio
            asyncio.run(provider.complete(LLMRequest(
                model="gpt-4", system="", prompt="hello"
            )))


def test_anthropic_missing_key_raises_at_call_time_not_startup():
    from app.integrations.llm.anthropic import AnthropicProvider
    provider = AnthropicProvider()
    with patch("app.integrations.llm.anthropic.settings") as mock_settings:
        mock_settings.anthropic_api_key = None
        with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
            import asyncio
            asyncio.run(provider.complete(LLMRequest(
                model="claude-3", system="", prompt="hello"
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
                "model": "gpt-4",
                "system": "You are helpful",
                "prompt": "Summarize this: Hello world",
            },
        )
        executor = LLMExecutor()
        result = await executor.execute(ctx)

    mock_provider.complete.assert_called_once()
    call_args: LLMRequest = mock_provider.complete.call_args[0][0]
    assert call_args.model == "gpt-4"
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
            resolved_inputs={"model": "gpt-4", "system": "", "prompt": "hi"},
        )
        result = await LLMExecutor().execute(ctx)

    assert result == {"response": "This is a mocked LLM response."}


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
                "model": "gpt-4", "system": "", "prompt": "hi",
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
            resolved_inputs={"model": "gpt-4", "system": "", "prompt": "hi"},
        )
        await LLMExecutor().execute(ctx)

    req: LLMRequest = mock_provider.complete.call_args[0][0]
    assert req.temperature is None   # executor leaves None; provider uses model default
    assert req.max_tokens is None


# ---------------------------------------------------------------------------
# Full pipeline run: input → llm (mocked) → output
# ---------------------------------------------------------------------------


def test_full_pipeline_with_mocked_llm(client, mock_llm_response, mock_model_config):
    """The canonical test-sample pipeline should now succeed end-to-end."""
    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(return_value=mock_llm_response)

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
                        "model": "gpt-4",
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

    # The prompt sent to the LLM should have the variable resolved
    req: LLMRequest = mock_provider.complete.call_args[0][0]
    assert req.prompt == "Summarize this: Hello world"

    # The final output should contain the mocked LLM response
    assert body["final_outputs"]["output_0"]["value"] == "This is a mocked LLM response."
