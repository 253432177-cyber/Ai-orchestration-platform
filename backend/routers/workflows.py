import asyncio
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.message import Message
from backend.schemas import (
    WorkflowCreate,
    WorkflowResponse,
    WorkflowRunRequest,
    WorkflowRunResponse,
    WorkflowRunStartResponse,
    WorkflowUpdate,
)
from backend.services import workflow_service
from backend.services.workflow_service import execute_workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.get("", response_model=list[WorkflowResponse])
def list_workflows(db: Session = Depends(get_db)):
    return workflow_service.list_workflows(db)


@router.post("", response_model=WorkflowResponse, status_code=201)
def create_workflow(payload: WorkflowCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    nodes = data.get("nodes") or []
    if nodes and not data.get("entry_node"):
        data["entry_node"] = nodes[0].get("id")
    return workflow_service.create_workflow(db, data)


@router.get("/runs/{run_id}", response_model=WorkflowRunResponse)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = workflow_service.get_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(workflow_id: str, db: Session = Depends(get_db)):
    wf = workflow_service.get_workflow(db, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return wf


@router.put("/{workflow_id}", response_model=WorkflowResponse)
def update_workflow(
    workflow_id: str,
    payload: WorkflowUpdate,
    db: Session = Depends(get_db),
):
    wf = workflow_service.get_workflow(db, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow_service.update_workflow(db, wf, payload.model_dump(exclude_unset=True))


@router.delete("/{workflow_id}", status_code=204)
def delete_workflow(workflow_id: str, db: Session = Depends(get_db)):
    wf = workflow_service.get_workflow(db, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    workflow_service.delete_workflow(db, wf)


@router.post("/{workflow_id}/run", response_model=WorkflowRunStartResponse)
async def run_workflow(
    workflow_id: str,
    payload: WorkflowRunRequest,
    db: Session = Depends(get_db),
):
    wf = workflow_service.get_workflow(db, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if not wf.nodes:
        raise HTTPException(status_code=400, detail="Workflow has no nodes")

    run = workflow_service.create_run(db, workflow_id)
    asyncio.create_task(execute_workflow(workflow_id, run.id, payload.message))
    return WorkflowRunStartResponse(run_id=run.id, status=run.status)


@router.get("/{workflow_id}/runs", response_model=list[WorkflowRunResponse])
def list_workflow_runs(workflow_id: str, db: Session = Depends(get_db)):
    wf = workflow_service.get_workflow(db, workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow_service.list_runs(db, workflow_id)


@router.get("/runs/{run_id}/messages", response_model=list)
def get_run_messages(run_id: str, db: Session = Depends(get_db)):
    run = workflow_service.get_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    messages = (
        db.query(Message)
        .filter(Message.workflow_run_id == run_id)
        .order_by(Message.timestamp.asc())
        .all()
    )
    return messages
