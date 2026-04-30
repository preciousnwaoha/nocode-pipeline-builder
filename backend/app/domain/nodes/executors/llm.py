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
      model       — frontend display name, e.g. "gpt-4"
      system      — system prompt (optional)
      prompt      — user prompt
      temperature — float, optional (falls back to model's default)
      maxTokens   — int, optional (falls back to model's max_output_tokens)

    Outputs:
      response    — the LLM's text response

    Only the `chat` capability is handled here. When image/audio capabilities
    are added, this executor will branch on model_config.capabilities to call
    the appropriate handler and return different output fields.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        model = ctx.resolved_inputs.get("model", "gpt-4")
        provider, model_config = get_provider_and_model(model)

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
            prompt=ctx.resolved_inputs.get("prompt", ""),
            temperature=temperature,
            max_tokens=max_tokens,
        )

        response = await provider.complete(request)
        return {"response": response.content}
