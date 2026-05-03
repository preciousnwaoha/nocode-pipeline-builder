from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import KnowledgeBaseModel


class KnowledgeBaseRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def create(
        self,
        name: str,
        embedding_model: str,
        description: Optional[str] = None,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ) -> KnowledgeBaseModel:
        row = KnowledgeBaseModel(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            embedding_model=embedding_model,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            doc_count=0,
            chunk_count=0,
        )
        self._s.add(row)
        await self._s.commit()
        await self._s.refresh(row)
        return row

    async def get(self, kb_id: str) -> Optional[KnowledgeBaseModel]:
        return await self._s.get(KnowledgeBaseModel, kb_id)

    async def list_all(self) -> list[KnowledgeBaseModel]:
        result = await self._s.execute(
            select(KnowledgeBaseModel).order_by(KnowledgeBaseModel.created_at.desc())
        )
        return list(result.scalars().all())

    async def update(
        self,
        kb_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Optional[KnowledgeBaseModel]:
        row = await self._s.get(KnowledgeBaseModel, kb_id)
        if row is None:
            return None
        if name is not None:
            row.name = name
        if description is not None:
            row.description = description
        row.updated_at = datetime.now(timezone.utc)
        await self._s.commit()
        await self._s.refresh(row)
        return row

    async def update_counts(
        self,
        kb_id: str,
        delta_docs: int = 0,
        delta_chunks: int = 0,
    ) -> Optional[KnowledgeBaseModel]:
        """Increment doc/chunk counters after an upsert operation."""
        row = await self._s.get(KnowledgeBaseModel, kb_id)
        if row is None:
            return None
        row.doc_count = max(0, row.doc_count + delta_docs)
        row.chunk_count = max(0, row.chunk_count + delta_chunks)
        row.updated_at = datetime.now(timezone.utc)
        await self._s.commit()
        await self._s.refresh(row)
        return row

    async def reset_counts(self, kb_id: str) -> Optional[KnowledgeBaseModel]:
        """Reset counters to zero after clearing all chunks."""
        row = await self._s.get(KnowledgeBaseModel, kb_id)
        if row is None:
            return None
        row.doc_count = 0
        row.chunk_count = 0
        row.updated_at = datetime.now(timezone.utc)
        await self._s.commit()
        await self._s.refresh(row)
        return row

    async def delete(self, kb_id: str) -> bool:
        row = await self._s.get(KnowledgeBaseModel, kb_id)
        if row is None:
            return False
        await self._s.delete(row)
        await self._s.commit()
        return True
