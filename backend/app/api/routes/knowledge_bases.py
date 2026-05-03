from __future__ import annotations

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import get_session
from app.db.repositories.knowledge_bases import KnowledgeBaseRepository
from app.integrations.embeddings.router import AVAILABLE_EMBEDDING_MODELS, DEFAULT_EMBEDDING_MODEL
from app.integrations.vector.router import get_vector_store

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class KBCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
    chunk_size: int = 512
    chunk_overlap: int = 50


class KBUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class KBResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    doc_count: int
    chunk_count: int
    created_at: Optional[str]
    updated_at: Optional[str]


class ChunkResponse(BaseModel):
    id: str
    doc_id: str
    chunk_index: int
    text: str
    metadata: dict


class EmbeddingModelsResponse(BaseModel):
    models: List[str]
    default: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_response(row) -> KBResponse:
    return KBResponse(
        id=row.id,
        name=row.name,
        description=row.description,
        embedding_model=row.embedding_model,
        chunk_size=row.chunk_size,
        chunk_overlap=row.chunk_overlap,
        doc_count=row.doc_count,
        chunk_count=row.chunk_count,
        created_at=row.created_at.isoformat() if row.created_at else None,
        updated_at=row.updated_at.isoformat() if row.updated_at else None,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/embedding-models", response_model=EmbeddingModelsResponse)
def list_embedding_models():
    """Return available embedding models for the KB creation form."""
    return EmbeddingModelsResponse(
        models=AVAILABLE_EMBEDDING_MODELS,
        default=DEFAULT_EMBEDDING_MODEL,
    )


@router.get("", response_model=List[KBResponse])
async def list_knowledge_bases(session: AsyncSession = Depends(get_session)):
    repo = KnowledgeBaseRepository(session)
    rows = await repo.list_all()
    return [_to_response(r) for r in rows]


@router.post("", response_model=KBResponse, status_code=201)
async def create_knowledge_base(
    body: KBCreateRequest,
    session: AsyncSession = Depends(get_session),
):
    repo = KnowledgeBaseRepository(session)
    row = await repo.create(
        name=body.name,
        embedding_model=body.embedding_model,
        description=body.description,
        chunk_size=body.chunk_size,
        chunk_overlap=body.chunk_overlap,
    )
    return _to_response(row)


@router.get("/{kb_id}", response_model=KBResponse)
async def get_knowledge_base(
    kb_id: str,
    session: AsyncSession = Depends(get_session),
):
    repo = KnowledgeBaseRepository(session)
    row = await repo.get(kb_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Knowledge base '{kb_id}' not found.")
    return _to_response(row)


@router.put("/{kb_id}", response_model=KBResponse)
async def update_knowledge_base(
    kb_id: str,
    body: KBUpdateRequest,
    session: AsyncSession = Depends(get_session),
):
    repo = KnowledgeBaseRepository(session)
    row = await repo.update(kb_id, name=body.name, description=body.description)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Knowledge base '{kb_id}' not found.")
    return _to_response(row)


@router.delete("/{kb_id}", status_code=204)
async def delete_knowledge_base(
    kb_id: str,
    session: AsyncSession = Depends(get_session),
):
    repo = KnowledgeBaseRepository(session)
    row = await repo.get(kb_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Knowledge base '{kb_id}' not found.")

    # Drop the ChromaDB collection first, then the DB record
    vs = get_vector_store()
    await vs.delete_kb(kb_id)

    await repo.delete(kb_id)


@router.get("/{kb_id}/chunks", response_model=List[ChunkResponse])
async def list_chunks(
    kb_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
):
    """Paginated list of stored chunks for the Knowledge Base viewer UI."""
    repo = KnowledgeBaseRepository(session)
    row = await repo.get(kb_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Knowledge base '{kb_id}' not found.")

    vs = get_vector_store()
    chunks = await vs.list_chunks(kb_id, limit=limit, offset=offset)
    return [
        ChunkResponse(
            id=c.id,
            doc_id=c.doc_id,
            chunk_index=c.chunk_index,
            text=c.text,
            metadata=c.metadata,
        )
        for c in chunks
    ]


@router.delete("/{kb_id}/chunks", status_code=200)
async def clear_chunks(
    kb_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Clear all chunks from a Knowledge Base (keeps the KB record)."""
    repo = KnowledgeBaseRepository(session)
    row = await repo.get(kb_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Knowledge base '{kb_id}' not found.")

    vs = get_vector_store()
    deleted = await vs.clear_kb(kb_id)
    await repo.reset_counts(kb_id)

    return {"deleted_chunks": deleted}
