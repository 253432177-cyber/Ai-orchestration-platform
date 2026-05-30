from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


ALLOWED_MODELS = {
    "llama3-70b-8192",
    "llama3-8b-8192",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
    "llama-3.1-70b-versatile",
    "llama-3.1-8b-instant",
}
AVAILABLE_TOOLS = {"web_search", "calculator", "summarizer", "send_message"}


class AgentBase(BaseModel):
    name: str
    role: str = "assistant"
    system_prompt: str = "You are a helpful AI assistant."
    model: str = "llama3-70b-8192"
    tools: list[str] = Field(default_factory=list)
    channels: list[str] = Field(default_factory=list)
    memory_enabled: bool = False
    schedule_cron: Optional[str] = None
    guardrails: dict[str, Any] = Field(default_factory=dict)


class AgentCreate(AgentBase):
    pass


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    system_prompt: Optional[str] = None
    model: Optional[str] = None
    tools: Optional[list[str]] = None
    channels: Optional[list[str]] = None
    memory_enabled: Optional[bool] = None
    schedule_cron: Optional[str] = None
    guardrails: Optional[dict[str, Any]] = None


class AgentResponse(AgentBase):
    id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AgentTestRequest(BaseModel):
    message: str


class AgentTestResponse(BaseModel):
    response: str
    agent_id: str


class WorkflowNodeSchema(BaseModel):
    id: str
    agent_id: str
    position: Optional[dict[str, float]] = None
    data: Optional[dict[str, Any]] = None


class WorkflowEdgeSchema(BaseModel):
    source: str
    target: str
    condition: Optional[str] = "always"
    value: Optional[str] = None
    contains: Optional[str] = None


class WorkflowCreate(BaseModel):
    name: str
    description: Optional[str] = None
    nodes: list[dict] = Field(default_factory=list)
    edges: list[dict] = Field(default_factory=list)
    entry_node: Optional[str] = None


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    nodes: Optional[list[dict]] = None
    edges: Optional[list[dict]] = None
    entry_node: Optional[str] = None


class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    nodes: list[dict]
    edges: list[dict]
    entry_node: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkflowRunResponse(BaseModel):
    id: str
    workflow_id: str
    status: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    result: Optional[dict[str, Any]] = None

    model_config = {"from_attributes": True}


class WorkflowRunRequest(BaseModel):
    message: str


class WorkflowRunStartResponse(BaseModel):
    run_id: str
    status: str


class MessageResponse(BaseModel):
    id: str
    agent_id: Optional[str] = None
    workflow_run_id: Optional[str] = None
    role: str
    content: str
    channel: Optional[str] = None
    external_user_id: Optional[str] = None
    timestamp: datetime

    model_config = {"from_attributes": True}


class ConversationSummary(BaseModel):
    channel: str
    external_user_id: str
    last_at: datetime
    count: int
    last_content: Optional[str] = None
