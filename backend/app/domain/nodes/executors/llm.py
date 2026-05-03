from __future__ import annotations

from typing import Any, AsyncGenerator, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.integrations.llm.base import LLMRequest
from app.integrations.llm.pricing import estimate_cost
from app.integrations.llm.router import get_provider_and_model


class LLMExecutor(BaseNodeExecutor):
    """
    Executes an LLM node using the appropriate provider for the selected model.

    Inputs (from ctx.resolved_inputs — all {{ vars }} already substituted):
      model       — frontend display name, e.g. "gpt-4o"
      provider    — frontend-only hint (ignored for routing; model name is sufficient)
      system      — system prompt (optional)
      prompt      — user prompt (required; may not be empty after resolution)
      temperature — float, optional (falls back to model's default)
      maxTokens   — int, optional (falls back to provider default)

    Outputs (user-visible):
      response             — the LLM's text response
      usage_input_tokens   — prompt token count
      usage_output_tokens  — completion token count
      cost_estimate        — estimated USD cost (None if model not in pricing table)

    Internal outputs (prefixed _meta_; stripped by the run repository before storage):
      _meta_model          — actual API model ID used
      _meta_provider       — provider name (e.g. "openai", "anthropic")
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        # `provider` field is frontend-only UX; routing is by model display name
        model = ctx.resolved_inputs.get("model", "gpt-4o")
        provider, model_config = get_provider_and_model(model)

        prompt = ctx.resolved_inputs.get("prompt", "")
        if not str(prompt).strip():
            raise ValueError(
                f"LLM node '{ctx.node_id}': prompt is empty after variable resolution. "
                "Ensure all referenced input variables contain non-empty values."
            )

        temperature = ctx.resolved_inputs.get("temperature")
        if temperature is not None:
            try:
                temperature = float(temperature)
            except (TypeError, ValueError):
                temperature = None

        max_tokens = ctx.resolved_inputs.get("maxTokens")
        if max_tokens is not None:
            try:
                max_tokens = int(max_tokens)
            except (TypeError, ValueError):
                max_tokens = None

        request = LLMRequest(
            model=model,
            system=ctx.resolved_inputs.get("system", ""),
            prompt=str(prompt),
            temperature=temperature,
            max_tokens=max_tokens,
        )

        response = await provider.complete(request)

        cost = estimate_cost(
            model_config.api_id,
            response.usage.input_tokens,
            response.usage.output_tokens,
        )

        return {
            # User-facing outputs
            "response":            response.content,
            "usage_input_tokens":  response.usage.input_tokens,
            "usage_output_tokens": response.usage.output_tokens,
            "cost_estimate":       cost,
            # Internal metadata — stripped by run repository before storage
            "_meta_model":         response.model,
            "_meta_provider":      provider.config.name,
        }

    async def stream_execute(
        self, ctx: NodeExecutionContext
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Streaming variant: yields token chunks then a final "done" event.
        The final "done" event carries the same outputs dict as execute().
        """
        model = ctx.resolved_inputs.get("model", "gpt-4o")
        provider, model_config = get_provider_and_model(model)

        prompt = ctx.resolved_inputs.get("prompt", "")
        if not str(prompt).strip():
            raise ValueError(
                f"LLM node '{ctx.node_id}': prompt is empty after variable resolution."
            )

        temperature = ctx.resolved_inputs.get("temperature")
        if temperature is not None:
            try:
                temperature = float(temperature)
            except (TypeError, ValueError):
                temperature = None

        max_tokens = ctx.resolved_inputs.get("maxTokens")
        if max_tokens is not None:
            try:
                max_tokens = int(max_tokens)
            except (TypeError, ValueError):
                max_tokens = None

        request = LLMRequest(
            model=model,
            system=ctx.resolved_inputs.get("system", ""),
            prompt=str(prompt),
            temperature=temperature,
            max_tokens=max_tokens,
        )

        full_response = ""
        final_usage = None
        final_model = model_config.api_id if model_config else model

        async for chunk in provider.stream_complete(request):
            if chunk.token:
                full_response += chunk.token
                yield {"type": "token", "token": chunk.token}
            if chunk.is_final and chunk.usage:
                final_usage = chunk.usage

        cost = estimate_cost(
            final_model,
            final_usage.input_tokens if final_usage else 0,
            final_usage.output_tokens if final_usage else 0,
        ) if final_usage else None

        yield {
            "type": "done",
            "outputs": {
                "response":            full_response,
                "usage_input_tokens":  final_usage.input_tokens  if final_usage else None,
                "usage_output_tokens": final_usage.output_tokens if final_usage else None,
                "cost_estimate":       cost,
                "_meta_model":         final_model,
                "_meta_provider":      provider.config.name,
            },
        }
