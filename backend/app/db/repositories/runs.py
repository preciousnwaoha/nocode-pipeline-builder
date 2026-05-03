from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import NodeRunModel, RunModel


class RunRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def create(
        self,
        run_id: str,
        definition: dict[str, Any],
        workflow_id: str | None = None,
    ) -> RunModel:
        row = RunModel(
            id=run_id,
            workflow_id=workflow_id,
            status="running",
            definition=definition,
            started_at=datetime.now(timezone.utc),
        )
        self._s.add(row)
        await self._s.commit()
        await self._s.refresh(row)
        return row

    async def complete(
        self,
        run_id: str,
        status: str,
        final_outputs: dict[str, Any],
        error: str | None,
        node_results: list[Any],
    ) -> RunModel | None:
        row = await self._s.get(RunModel, run_id)
        if row is None:
            return None
        row.status = status
        row.final_outputs = final_outputs
        row.error = error
        row.completed_at = datetime.now(timezone.utc)

        for nr in node_results:
            # Work on a copy so we can pop internal meta fields without mutating the
            # original dict (the engine may reference it after this call returns).
            outputs: dict = dict(nr.outputs or {})

            # Extract LLM metadata written by LLMExecutor — not stored as user outputs
            meta_model    = outputs.pop("_meta_model", None)
            meta_provider = outputs.pop("_meta_provider", None)

            # Token usage — present only for LLM nodes
            input_tok  = outputs.pop("usage_input_tokens", None)
            output_tok = outputs.pop("usage_output_tokens", None)
            cost       = outputs.pop("cost_estimate", None)
            token_usage = (
                {"input_tokens": input_tok, "output_tokens": output_tok,
                 "total_tokens": (input_tok or 0) + (output_tok or 0)}
                if input_tok is not None else None
            )

            self._s.add(NodeRunModel(
                id=str(uuid.uuid4()),
                run_id=run_id,
                node_id=nr.node_id,
                node_type=nr.node_id.rsplit("_", 1)[0] if "_" in nr.node_id else nr.node_id,
                status="error" if nr.error else "success",
                outputs=outputs,
                error=nr.error,
                model=meta_model,
                provider=meta_provider,
                token_usage=token_usage,
                cost_estimate=cost,
            ))

        await self._s.commit()
        await self._s.refresh(row)
        return row

    async def get(self, run_id: str) -> RunModel | None:
        result = await self._s.execute(
            select(RunModel)
            .where(RunModel.id == run_id)
            .options(selectinload(RunModel.node_runs))
        )
        return result.scalar_one_or_none()

    async def list_recent(
        self,
        workflow_id: str | None = None,
        limit: int = 50,
    ) -> list[RunModel]:
        q = select(RunModel).order_by(RunModel.started_at.desc()).limit(limit)
        if workflow_id is not None:
            q = q.where(RunModel.workflow_id == workflow_id)
        result = await self._s.execute(q)
        return list(result.scalars().all())
