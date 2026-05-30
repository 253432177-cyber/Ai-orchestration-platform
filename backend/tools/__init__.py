from backend.tools.calculator import calculator
from backend.tools.send_message import send_message
from backend.tools.summarizer import summarizer
from backend.tools.web_search import web_search

TOOL_REGISTRY = {
    "web_search": web_search,
    "calculator": calculator,
    "summarizer": summarizer,
    "send_message": send_message,
}


def load_tools(names: list[str]):
    tools = []
    for name in names or []:
        if name in TOOL_REGISTRY:
            tools.append(TOOL_REGISTRY[name])
    return tools
