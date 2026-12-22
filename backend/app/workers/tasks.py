from uuid import UUID

from app.db.session import SessionLocal
from app.models.execution import ExecutionStatus
from app.workers.celery_app import celery_app
from app.workflow_engine.engine import WorkflowEngine, calculate_backoff_seconds


@celery_app.task(bind=True, name="smartflow.execute_workflow")
def execute_workflow_task(self, execution_id: str) -> dict[str, str]:
    """Execute a workflow run asynchronously and schedule exponential-backoff retries on failure."""
    db = SessionLocal()
    try:
        engine = WorkflowEngine(db)
        execution = engine.execute(UUID(execution_id))

        if execution.status == ExecutionStatus.RETRYING:
            delay = calculate_backoff_seconds(execution.attempt_count)
            raise self.retry(
                exc=RuntimeError(execution.error_message or "Workflow execution failed"),
                countdown=delay,
                max_retries=max(execution.max_attempts - 1, 0),
            )

        return {"execution_id": str(execution.id), "status": execution.status.value}
    finally:
        db.close()
