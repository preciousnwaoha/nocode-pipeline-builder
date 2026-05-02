from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import get_session
from app.db.repositories.workflows import WorkflowRepository
from app.db.repositories.runs import RunRepository
from app.domain.execution.engine import ExecutionEngine
from app.domain.nodes.registry import default_registry
from app.domain.workflow.validator import validate_workflow
from app.schemas.workflow import (
    RunResponse,
    ValidationResult,
    WorkflowDefinition,
    WorkflowListItem,
    WorkflowRecord,
    WorkflowSaveRequest,
    WorkflowUpdateRequest,
)

router = APIRouter(prefix="/workflows", tags=["workflows"])


def get_engine() -> ExecutionEngine:
    return ExecutionEngine(default_registry)


# ---------------------------------------------------------------------------
# Execution endpoints (unchanged contract)
# ---------------------------------------------------------------------------

@router.post("/validate", response_model=ValidationResult)
def validate_workflow_route(workflow: WorkflowDefinition):
    return validate_workflow(workflow)


@router.post("/run", response_model=RunResponse)
async def run_workflow_route(
    workflow: WorkflowDefinition,
    workflow_id: Optional[str] = None,
    engine: ExecutionEngine = Depends(get_engine),
    session: AsyncSession = Depends(get_session),
):
    run_repo = RunRepository(session)

    result = await engine.run(workflow)

    # Persist regardless of success/failure
    definition_dict = workflow.model_dump()
    await run_repo.create(result.run_id, definition_dict, workflow_id)
    await run_repo.complete(
        result.run_id,
        status="success" if result.is_success else "error",
        final_outputs=result.final_outputs,
        error=result.error,
        node_results=result.node_results,
    )

    return RunResponse(
        run_id=result.run_id,
        is_success=result.is_success,
        node_results=[
            {"node_id": r.node_id, "outputs": r.outputs, "error": r.error}
            for r in result.node_results
        ],
        final_outputs=result.final_outputs,
        error=result.error,
    )


# ---------------------------------------------------------------------------
# Workflow CRUD
# Note: static paths (/validate, /run) must be declared before /{workflow_id}
# ---------------------------------------------------------------------------

@router.get("", response_model=List[WorkflowListItem])
async def list_workflows(session: AsyncSession = Depends(get_session)):
    repo = WorkflowRepository(session)
    rows = await repo.list_all()
    return [
        WorkflowListItem(
            id=r.id,
            name=r.name,
            description=r.description,
            created_at=r.created_at.isoformat() if r.created_at else None,
            updated_at=r.updated_at.isoformat() if r.updated_at else None,
        )
        for r in rows
    ]


@router.post("", response_model=WorkflowRecord, status_code=201)
async def create_workflow(
    body: WorkflowSaveRequest,
    session: AsyncSession = Depends(get_session),
):
    repo = WorkflowRepository(session)
    row = await repo.create(
        name=body.name,
        definition=body.definition.model_dump(),
        description=body.description,
    )
    return _to_record(row)


@router.get("/{workflow_id}", response_model=WorkflowRecord)
async def get_workflow(
    workflow_id: str,
    session: AsyncSession = Depends(get_session),
):
    repo = WorkflowRepository(session)
    row = await repo.get(workflow_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found.")
    return _to_record(row)


@router.put("/{workflow_id}", response_model=WorkflowRecord)
async def update_workflow(
    workflow_id: str,
    body: WorkflowUpdateRequest,
    session: AsyncSession = Depends(get_session),
):
    repo = WorkflowRepository(session)
    row = await repo.update(
        workflow_id,
        name=body.name,
        description=body.description,
        definition=body.definition.model_dump() if body.definition else None,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found.")
    return _to_record(row)


@router.delete("/{workflow_id}", status_code=204)
async def delete_workflow(
    workflow_id: str,
    session: AsyncSession = Depends(get_session),
):
    repo = WorkflowRepository(session)
    deleted = await repo.delete(workflow_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found.")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_record(row) -> WorkflowRecord:
    return WorkflowRecord(
        id=row.id,
        name=row.name,
        description=row.description,
        created_at=row.created_at.isoformat() if row.created_at else None,
        updated_at=row.updated_at.isoformat() if row.updated_at else None,
        definition=WorkflowDefinition(**row.definition) if row.definition else WorkflowDefinition(),
    )
