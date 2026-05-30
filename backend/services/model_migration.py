import os

from sqlalchemy.orm import Session

from backend.models.agent import Agent

DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "llama3-70b-8192")

# Any model id that is no longer available on Groq
DECOMMISSIONED_MODELS = {
    "openai/gpt-oss-120b",
    "gpt-4",
    "gpt-3.5-turbo",
}


def migrate_decommissioned_models(db: Session) -> int:
    """Upgrade agents on deprecated/non-existent model ids to the current default."""
    updated = 0
    for agent in db.query(Agent).all():
        if agent.model in DECOMMISSIONED_MODELS:
            agent.model = DEFAULT_MODEL
            updated += 1
    if updated:
        db.commit()
    return updated
