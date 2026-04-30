from __future__ import annotations

from typing import Any, Dict

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor
from app.integrations.llm.base import LLMRequest
from app.integrations.llm.router import get_provider_and_model


class LLMExecutor(BaseNodeExecutor):
    """
    Executes an LLM node using the appropriate provider for the selected model.

    Inputs (from ctx.resolved_inputs — all {{ vars }} already substituted):
      model       — frontend display name, e.g. "gpt-4o"
      system      — system prompt (optional)
      prompt      — user prompt (required; may not be empty after resolution)
      temperature — float, optional (falls back to model's default)
      maxTokens   — int, optional (falls back to provider default)

    Outputs:
      response    — the LLM's text response

    Only the `chat` capability is handled here. When image/audio capabilities
    are added, this executor will branch on model_config.capabilities to call
    the appropriate handler and return different output fields.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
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
        return {"response": response.content}
