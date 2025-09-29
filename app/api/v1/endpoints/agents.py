from fastapi import APIRouter, Depends, HTTPException, status

from app.services.agent_orchestrator import AgentOrchestrator

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/{job_name}/trigger", status_code=status.HTTP_202_ACCEPTED)
def trigger_agent(job_name: str) -> dict[str, str]:
    orchestrator = AgentOrchestrator()
    if not orchestrator.job_exists(job_name):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent job not found")
    orchestrator.enqueue_manual_run(job_name)
    return {"message": f"Job '{job_name}' enqueued"}
