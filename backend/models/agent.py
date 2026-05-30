import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, String, Text
from sqlalchemy.types import JSON

from backend.database import Base


class Agent(Base):
    __tablename__ = "agents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    role = Column(String(255), nullable=False, default="assistant")
    system_prompt = Column(Text, nullable=False, default="You are a helpful AI assistant.")
    model = Column(String(64), nullable=False, default="openai/gpt-oss-120b")
    tools = Column(JSON, nullable=False, default=list)
    channels = Column(JSON, nullable=False, default=list)
    memory_enabled = Column(Boolean, nullable=False, default=False)
    schedule_cron = Column(String(128), nullable=True)
    guardrails = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
