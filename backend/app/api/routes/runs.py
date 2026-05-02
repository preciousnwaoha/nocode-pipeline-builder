from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import get_session
from app.db.repositories.runs import RunRepository
from app.schemas.workflow import NodeRunRecord, RunListItem, RunRecord

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("", response_model=List[RunListItem])
async def list_runs(
    workflow_id: Optional[str] = None,
    limit: int = 50,
    session: AsyncSession = Depends(get_session),
):
    repo = RunRepository(session)
    rows = await repo.list_recent(workflow_id=workflow_id, limit=min(limit, 200))
    return [
        RunListItem(
            id=r.id,
            workflow_id=r.workflow_id,
            workflow_name=r.workflow.name if r.workflow else None,
            status=r.status,
            error=r.error,
            started_at=r.started_at.isoformat() if r.started_at else None,
            completed_at=r.completed_at.isoformat() if r.completed_at else None,
        )
        for r in rows
    ]


@router.get("/{run_id}", response_model=RunRecord)
async def get_run(
    run_id: str,
    session: AsyncSession = Depends(get_session),
):
    repo = RunRepository(session)
    row = await repo.get(run_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    return RunRecord(
        id=row.id,
        workflow_id=row.workflow_id,
        status=row.status,
        error=row.error,
        started_at=row.started_at.isoformat() if row.started_at else None,
        completed_at=row.completed_at.isoformat() if row.completed_at else None,
        final_outputs=row.final_outputs or {},
        node_runs=[
            NodeRunRecord(
                node_id=nr.node_id,
                node_type=nr.node_type,
                status=nr.status,
                outputs=nr.outputs or {},
                error=nr.error,
            )
            for nr in row.node_runs
        ],
    )
