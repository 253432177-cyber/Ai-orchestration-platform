import logging
import os
from datetime import datetime

from telegram.ext import Application, MessageHandler, filters

from backend.database import SessionLocal
from backend.models.agent import Agent
from backend.models.message import Message
from backend.routers.ws import broadcast
from backend.services.runtime import run_single_agent_graph, utc_now_iso

logger = logging.getLogger(__name__)


class TelegramChannelService:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.agent_id = os.getenv("TELEGRAM_AGENT_ID", "")
        self.app: Application | None = None

    async def start(self) -> None:
        if not self.token:
            logger.warning("TELEGRAM_BOT_TOKEN not set — Telegram bot disabled")
            return
        self.app = Application.builder().token(self.token).build()
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle))
        await self.app.initialize()
        await self.app.start()
        await self.app.updater.start_polling(drop_pending_updates=True)
        logger.info("Telegram bot started")

    async def stop(self) -> None:
        if not self.app:
            return
        try:
            if self.app.updater and self.app.updater.running:
                await self.app.updater.stop()
            await self.app.stop()
            await self.app.shutdown()
        except Exception as exc:
            logger.warning("Telegram shutdown: %s", exc)
        finally:
            self.app = None

    def _resolve_agent(self, db) -> Agent | None:
        if self.agent_id:
            agent = db.query(Agent).filter(Agent.id == self.agent_id).first()
            if agent:
                return agent
        for agent in db.query(Agent).all():
            if "telegram" in (agent.channels or []):
                return agent
        return None

    async def _handle(self, update, context) -> None:
        if not update.message or not update.message.text:
            return
        user_text = update.message.text
        external_user_id = str(update.effective_user.id if update.effective_user else "unknown")

        db = SessionLocal()
        try:
            agent = self._resolve_agent(db)
            if not agent:
                await update.message.reply_text("No Telegram-enabled agent configured.")
                return

            db.add(
                Message(
                    agent_id=agent.id,
                    role="user",
                    content=user_text,
                    channel="telegram",
                    external_user_id=external_user_id,
                )
            )
            db.commit()

            await broadcast(
                {
                    "type": "agent_message",
                    "run_id": "",
                    "agent": agent.name,
                    "content": f"[in] {user_text}",
                    "timestamp": utc_now_iso(),
                }
            )

            response = await run_single_agent_graph(agent, user_text)

            db.add(
                Message(
                    agent_id=agent.id,
                    role="assistant",
                    content=response,
                    channel="telegram",
                    external_user_id=external_user_id,
                )
            )
            db.commit()

            await broadcast(
                {
                    "type": "agent_message",
                    "run_id": "",
                    "agent": agent.name,
                    "content": response,
                    "timestamp": utc_now_iso(),
                }
            )

            await update.message.reply_text(response)
        except Exception as exc:
            logger.exception("Telegram handler error: %s", exc)
            await update.message.reply_text(f"Error: {exc}")
        finally:
            db.close()


telegram_service = TelegramChannelService()
