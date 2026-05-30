from datetime import datetime
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.models.agent import Agent
from backend.schemas import ALLOWED_MODELS, AVAILABLE_TOOLS, AgentCreate, AgentUpdate


def validate_agent_payload(
    *,
    model: Optional[str] = None,
    tools: Optional[list[str]] = None,
) -> None:
    if model is not None and model not in ALLOWED_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid model '{model}'. Allowed: {sorted(ALLOWED_MODELS)}",
        )
    if tools is not None:
        unknown = set(tools) - AVAILABLE_TOOLS
        if unknown:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown tools: {sorted(unknown)}. Available: {sorted(AVAILABLE_TOOLS)}",
            )


def list_agents(db: Session) -> list[Agent]:
    return db.query(Agent).order_by(Agent.created_at.desc()).all()


def get_agent(db: Session, agent_id: str) -> Agent:
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


def create_agent(db: Session, payload: AgentCreate) -> Agent:
    validate_agent_payload(model=payload.model, tools=payload.tools)
    agent = Agent(**payload.model_dump())
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return agent


def update_agent(db: Session, agent_id: str, payload: AgentUpdate) -> Agent:
    agent = get_agent(db, agent_id)
    data = payload.model_dump(exclude_unset=True)
    validate_agent_payload(
        model=data.get("model"),
        tools=data.get("tools"),
    )
    for key, value in data.items():
        setattr(agent, key, value)
    agent.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(agent)
    return agent


def delete_agent(db: Session, agent_id: str) -> None:
    agent = get_agent(db, agent_id)
    db.delete(agent)
    db.commit()
