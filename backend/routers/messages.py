from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.message import Message
from backend.schemas import ConversationSummary, MessageResponse

router = APIRouter(prefix="/messages", tags=["messages"])


@router.get("", response_model=list[MessageResponse])
def list_messages(
    agent_id: Optional[str] = Query(None),
    run_id: Optional[str] = Query(None),
    channel: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(Message)
    if agent_id:
        q = q.filter(Message.agent_id == agent_id)
    if run_id:
        q = q.filter(Message.workflow_run_id == run_id)
    if channel:
        q = q.filter(Message.channel == channel)
    return q.order_by(Message.timestamp.desc()).limit(limit).all()


@router.get("/conversations", response_model=list[ConversationSummary])
def list_conversations(db: Session = Depends(get_db)):
    rows = (
        db.query(
            Message.channel,
            Message.external_user_id,
            func.max(Message.timestamp).label("last_at"),
            func.count(Message.id).label("count"),
        )
        .filter(Message.channel.isnot(None), Message.external_user_id.isnot(None))
        .group_by(Message.channel, Message.external_user_id)
        .order_by(func.max(Message.timestamp).desc())
        .all()
    )
    summaries = []
    for channel, external_user_id, last_at, count in rows:
        last_msg = (
            db.query(Message)
            .filter(
                Message.channel == channel,
                Message.external_user_id == external_user_id,
            )
            .order_by(Message.timestamp.desc())
            .first()
        )
        summaries.append(
            ConversationSummary(
                channel=channel or "unknown",
                external_user_id=external_user_id or "unknown",
                last_at=last_at,
                count=count,
                last_content=last_msg.content if last_msg else None,
            )
        )
    return summaries
