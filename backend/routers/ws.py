import asyncio
import json
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["websocket"])

_clients: set[WebSocket] = set()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def broadcast(event: dict) -> None:
    if "timestamp" not in event:
        event = {**event, "timestamp": _utc_now_iso()}
    payload = json.dumps(event)
    dead: list[WebSocket] = []
    for client in list(_clients):
        try:
            await client.send_text(payload)
        except Exception:
            dead.append(client)
    for client in dead:
        _clients.discard(client)


@router.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    await websocket.accept()
    _clients.add(websocket)
    try:
        while True:
            await asyncio.sleep(20)
            await websocket.send_text(
                json.dumps({"type": "ping", "content": "keepalive", "timestamp": _utc_now_iso()})
            )
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        _clients.discard(websocket)
