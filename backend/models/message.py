import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Text

from backend.database import Base


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id = Column(String(36), ForeignKey("agents.id"), nullable=True)
    workflow_run_id = Column(String(36), ForeignKey("workflow_runs.id"), nullable=True)
    role = Column(String(32), nullable=False)
    content = Column(Text, nullable=False)
    channel = Column(String(64), nullable=True)
    external_user_id = Column(String(128), nullable=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
