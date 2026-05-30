import asyncio

from langchain_core.tools import tool

_mailboxes: dict[str, asyncio.Queue] = {}


def get_mailbox(agent_name: str) -> asyncio.Queue:
    if agent_name not in _mailboxes:
        _mailboxes[agent_name] = asyncio.Queue()
    return _mailboxes[agent_name]


@tool
def send_message(recipient: str, message: str) -> str:
    """Send a message to another agent's mailbox queue."""
    mailbox = get_mailbox(recipient)
    mailbox.put_nowait(message)
    return f"Message queued for agent '{recipient}'."
