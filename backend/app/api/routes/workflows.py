from fastapi import APIRouter, Depends

from app.domain.execution.engine import ExecutionEngine
from app.domain.nodes.registry import default_registry
from app.domain.workflow.validator import validate_workflow
from app.schemas.workflow import RunResponse, ValidationResult, WorkflowDefinition

router = APIRouter(prefix="/workflows", tags=["workflows"])


def get_engine() -> ExecutionEngine:
    return ExecutionEngine(default_registry)


@router.post("/validate", response_model=ValidationResult)
def validate_workflow_route(workflow: WorkflowDefinition):
    return validate_workflow(workflow)


@router.post("/run", response_model=RunResponse)
async def run_workflow_route(
    workflow: WorkflowDefinition,
    engine: ExecutionEngine = Depends(get_engine),
):
    result = await engine.run(workflow)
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
