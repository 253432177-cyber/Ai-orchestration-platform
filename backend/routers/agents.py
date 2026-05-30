from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import (
    AgentCreate,
    AgentResponse,
    AgentTestRequest,
    AgentTestResponse,
    AgentUpdate,
)
from backend.services import agent_service
from backend.services.runtime import run_single_agent_graph

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=list[AgentResponse])
def list_agents(db: Session = Depends(get_db)):
    return agent_service.list_agents(db)


@router.post("", response_model=AgentResponse, status_code=201)
def create_agent(payload: AgentCreate, db: Session = Depends(get_db)):
    return agent_service.create_agent(db, payload)


@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    return agent_service.get_agent(db, agent_id)


@router.put("/{agent_id}", response_model=AgentResponse)
def update_agent(agent_id: str, payload: AgentUpdate, db: Session = Depends(get_db)):
    return agent_service.update_agent(db, agent_id, payload)


@router.delete("/{agent_id}", status_code=204)
def delete_agent(agent_id: str, db: Session = Depends(get_db)):
    agent_service.delete_agent(db, agent_id)


@router.post("/{agent_id}/test", response_model=AgentTestResponse)
async def test_agent(
    agent_id: str,
    payload: AgentTestRequest,
    db: Session = Depends(get_db),
):
    agent = agent_service.get_agent(db, agent_id)
    response = await run_single_agent_graph(agent, payload.message)
    return AgentTestResponse(response=response, agent_id=agent_id)
