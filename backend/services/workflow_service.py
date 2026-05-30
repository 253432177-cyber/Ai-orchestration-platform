import logging
from datetime import datetime

from langchain_core.messages import HumanMessage
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models.agent import Agent
from backend.models.message import Message
from backend.models.workflow import Workflow, WorkflowRun
from backend.routers.ws import broadcast
from backend.services.runtime import (
    build_workflow_graph,
    message_content,
    utc_now_iso,
)

logger = logging.getLogger(__name__)


def get_workflow(db: Session, workflow_id: str) -> Workflow | None:
    return db.query(Workflow).filter(Workflow.id == workflow_id).first()


def list_workflows(db: Session) -> list[Workflow]:
    return db.query(Workflow).order_by(Workflow.created_at.desc()).all()


def create_workflow(db: Session, data: dict) -> Workflow:
    wf = Workflow(**data)
    nodes = data.get("nodes") or []
    if nodes and not wf.entry_node:
        wf.entry_node = nodes[0].get("id")
    db.add(wf)
    db.commit()
    db.refresh(wf)
    return wf


def update_workflow(db: Session, workflow: Workflow, data: dict) -> Workflow:
    for key, value in data.items():
        if value is not None:
            setattr(workflow, key, value)
    db.commit()
    db.refresh(workflow)
    return workflow


def delete_workflow(db: Session, workflow: Workflow) -> None:
    db.delete(workflow)
    db.commit()


def list_runs(db: Session, workflow_id: str) -> list[WorkflowRun]:
    return (
        db.query(WorkflowRun)
        .filter(WorkflowRun.workflow_id == workflow_id)
        .order_by(WorkflowRun.started_at.desc())
        .all()
    )


def get_run(db: Session, run_id: str) -> WorkflowRun | None:
    return db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()


def create_run(db: Session, workflow_id: str) -> WorkflowRun:
    run = WorkflowRun(workflow_id=workflow_id, status="running")
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


async def execute_workflow(workflow_id: str, run_id: str, initial_message: str) -> None:
    db = SessionLocal()
    try:
        workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if not workflow:
            raise ValueError(f"Workflow {workflow_id} not found")

        nodes = workflow.nodes or []
        edges = workflow.edges or []
        agent_ids = {n["agent_id"] for n in nodes}
        agents = db.query(Agent).filter(Agent.id.in_(agent_ids)).all() if agent_ids else []
        agent_map = {a.id: a for a in agents}
        node_ids = {n["id"] for n in nodes}

        if len(agent_map) != len(agent_ids):
            raise ValueError("One or more workflow agents are missing")

        run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
        if not run:
            raise ValueError(f"Run {run_id} not found")

        await broadcast(
            {
                "type": "workflow_status",
                "run_id": run_id,
                "status": "running",
                "content": "started",
            }
        )

        db.add(
            Message(
                workflow_run_id=run_id,
                role="user",
                content=initial_message,
                channel="workflow",
            )
        )
        db.commit()

        compiled = build_workflow_graph(
            nodes, edges, agent_map, workflow.entry_node
        )
        input_state = {
            "messages": [HumanMessage(content=initial_message)],
            "run_id": run_id,
        }
        final_state: dict = dict(input_state)

        async for event in compiled.astream_events(input_state, version="v2"):
            kind = event.get("event")
            name = event.get("name", "")
            data = event.get("data") or {}

            if kind == "on_chat_model_stream":
                chunk = data.get("chunk")
                text = ""
                if chunk and hasattr(chunk, "content"):
                    text = chunk.content if isinstance(chunk.content, str) else ""
                if text:
                    await broadcast(
                        {
                            "type": "token",
                            "run_id": run_id,
                            "agent": final_state.get("last_agent"),
                            "content": text,
                        }
                    )

            if kind == "on_tool_start":
                await broadcast(
                    {
                        "type": "tool_call",
                        "run_id": run_id,
                        "agent": final_state.get("last_agent"),
                        "tool": name,
                        "input": str(data.get("input", "")),
                        "content": str(data.get("input", "")),
                    }
                )

            if kind == "on_chain_end" and name in node_ids:
                output = data.get("output") or {}
                if isinstance(output, dict):
                    final_state.update(output)
                    agent_name = output.get("last_agent") or name
                    msgs = output.get("messages") or []
                    content = message_content(msgs[-1]) if msgs else ""
                    agent_row = next((a for a in agents if a.name == agent_name), None)
                    db.add(
                        Message(
                            agent_id=agent_row.id if agent_row else None,
                            workflow_run_id=run_id,
                            role="agent",
                            content=content,
                            channel="workflow",
                        )
                    )
                    db.commit()
                    await broadcast(
                        {
                            "type": "agent_message",
                            "run_id": run_id,
                            "agent": agent_name,
                            "content": content,
                        }
                    )

        output_text = final_state.get("output") or ""
        if not output_text and final_state.get("messages"):
            output_text = message_content(final_state["messages"][-1])

        run.status = "completed"
        run.finished_at = datetime.utcnow()
        run.result = {"output": output_text, "last_agent": final_state.get("last_agent")}
        db.commit()

        await broadcast(
            {
                "type": "workflow_status",
                "run_id": run_id,
                "status": "completed",
                "content": output_text,
            }
        )

    except Exception as exc:
        logger.exception("Workflow run %s failed", run_id)
        try:
            run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
            if run:
                run.status = "failed"
                run.finished_at = datetime.utcnow()
                run.result = {"error": str(exc)}
                db.commit()
            await broadcast(
                {
                    "type": "workflow_status",
                    "run_id": run_id,
                    "status": "failed",
                    "content": str(exc),
                }
            )
        except Exception:
            logger.exception("Failed to mark run as failed")
    finally:
        db.close()
