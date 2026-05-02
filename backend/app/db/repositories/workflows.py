from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WorkflowModel


class WorkflowRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def create(
        self,
        name: str,
        definition: dict[str, Any],
        description: str | None = None,
        workflow_id: str | None = None,
    ) -> WorkflowModel:
        row = WorkflowModel(
            id=workflow_id or str(uuid.uuid4()),
            name=name,
            description=description,
            definition=definition,
        )
        self._s.add(row)
        await self._s.commit()
        await self._s.refresh(row)
        return row

    async def get(self, workflow_id: str) -> WorkflowModel | None:
        return await self._s.get(WorkflowModel, workflow_id)

    async def list_all(self, limit: int = 100) -> list[WorkflowModel]:
        result = await self._s.execute(
            select(WorkflowModel)
            .order_by(WorkflowModel.updated_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def update(
        self,
        workflow_id: str,
        name: str | None = None,
        description: str | None = None,
        definition: dict[str, Any] | None = None,
    ) -> WorkflowModel | None:
        row = await self.get(workflow_id)
        if row is None:
            return None
        if name is not None:
            row.name = name
        if description is not None:
            row.description = description
        if definition is not None:
            row.definition = definition
        await self._s.commit()
        await self._s.refresh(row)
        return row

    async def delete(self, workflow_id: str) -> bool:
        row = await self.get(workflow_id)
        if row is None:
            return False
        await self._s.delete(row)
        await self._s.commit()
        return True
