import json
import os
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Optional, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph

from backend.models.agent import Agent
from backend.tools import load_tools

MAX_TOOL_ITERATIONS = 5
# Memory: max messages from history to inject as context
MEMORY_HISTORY_LIMIT = 20


class WorkflowState(TypedDict, total=False):
    messages: list[BaseMessage]
    last_agent: str
    error: Optional[str]
    output: Optional[str]
    run_id: str


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def message_content(msg: BaseMessage) -> str:
    content = msg.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return json.dumps(content)
    return str(content)


def apply_guardrails(agent_config: Agent, text: str) -> Optional[str]:
    guardrails = agent_config.guardrails or {}
    forbidden = guardrails.get("forbidden_topics") or guardrails.get("forbidden") or []
    if isinstance(forbidden, str):
        forbidden = [t.strip() for t in forbidden.split(",") if t.strip()]
    lowered = text.lower()
    for topic in forbidden:
        if topic and str(topic).lower() in lowered:
            return f"Blocked by guardrails: topic '{topic}' is not allowed."
    return None


def execute_tool_calls(response: AIMessage, tools_by_name: dict) -> list[ToolMessage]:
    tool_messages: list[ToolMessage] = []
    for call in response.tool_calls or []:
        name = call["name"]
        tool = tools_by_name.get(name)
        args = call.get("args") or {}
        if tool is None:
            result = f"Unknown tool: {name}"
        else:
            try:
                result = tool.invoke(args)
            except Exception as exc:
                result = f"Tool error: {exc}"
        tool_messages.append(
            ToolMessage(content=str(result), tool_call_id=call["id"], name=name)
        )
    return tool_messages


def _load_memory_messages(agent_id: str) -> list[BaseMessage]:
    """Load recent conversation history for an agent (used when memory_enabled=True)."""
    try:
        from backend.database import SessionLocal
        from backend.models.message import Message

        db = SessionLocal()
        try:
            rows = (
                db.query(Message)
                .filter(Message.agent_id == agent_id)
                .order_by(Message.timestamp.desc())
                .limit(MEMORY_HISTORY_LIMIT)
                .all()
            )
            rows = list(reversed(rows))
            history: list[BaseMessage] = []
            for m in rows:
                if m.role in ("user",):
                    history.append(HumanMessage(content=m.content))
                elif m.role in ("assistant", "agent"):
                    history.append(AIMessage(content=m.content))
            return history
        finally:
            db.close()
    except Exception:
        return []


def build_agent_node(agent_config: Agent):
    """Build a LangGraph node from an Agent DB record."""
    tools = load_tools(agent_config.tools or [])
    tools_by_name = {t.name: t for t in tools}

    # Honour max_tokens guardrail
    guardrails = agent_config.guardrails or {}
    max_tokens = guardrails.get("max_tokens")
    llm_kwargs: dict[str, Any] = {
        "model": agent_config.model,
        "groq_api_key": os.getenv("GROQ_API_KEY"),
    }
    if isinstance(max_tokens, int) and max_tokens > 0:
        llm_kwargs["max_tokens"] = max_tokens

    llm = ChatGroq(**llm_kwargs)
    llm_with_tools = llm.bind_tools(tools) if tools else llm

    def agent_node(state: WorkflowState) -> dict:
        messages = list(state.get("messages") or [])

        # Inject memory (conversation history) before current messages
        if agent_config.memory_enabled and agent_config.id:
            history = _load_memory_messages(agent_config.id)
            if history:
                messages = history + messages

        if agent_config.system_prompt:
            messages = [SystemMessage(content=agent_config.system_prompt)] + messages

        last_human = next(
            (m for m in reversed(messages) if isinstance(m, HumanMessage)),
            None,
        )
        if last_human:
            blocked = apply_guardrails(agent_config, message_content(last_human))
            if blocked:
                return {
                    "messages": [AIMessage(content=blocked)],
                    "last_agent": agent_config.name,
                    "error": blocked,
                    "output": blocked,
                }

        conversation = list(messages)
        response: AIMessage | None = None
        for _ in range(MAX_TOOL_ITERATIONS):
            response = llm_with_tools.invoke(conversation)
            if not getattr(response, "tool_calls", None):
                break
            conversation.append(response)
            conversation.extend(execute_tool_calls(response, tools_by_name))

        if response is None:
            response = AIMessage(content="No response generated.")

        return {
            "messages": [response],
            "last_agent": agent_config.name,
            "output": message_content(response),
            "error": None,
        }

    return agent_node


def parse_condition(edge: dict) -> tuple[str, str]:
    raw = edge.get("condition") or "always"
    if ":" in raw:
        kind, value = raw.split(":", 1)
        return kind.strip(), value.strip()
    return raw, edge.get("value") or edge.get("contains") or ""


def evaluate_condition(edge: dict, state: WorkflowState) -> bool:
    condition, value = parse_condition(edge)
    if not condition or condition == "always":
        return True
    if condition == "if_error":
        return bool(state.get("error"))
    if condition == "if_output_contains":
        needle = (value or edge.get("value") or edge.get("contains") or "").lower()
        haystack = (state.get("output") or "").lower()
        last_msgs = state.get("messages") or []
        if last_msgs:
            haystack = message_content(last_msgs[-1]).lower()
        return needle in haystack if needle else False
    if condition == "custom":
        expr = edge.get("expression") or "true"
        try:
            return bool(eval(expr, {"__builtins__": {}}, {"state": state}))
        except Exception:
            return False
    return True


def make_router(edges: list[dict]):
    # Evaluate specific conditions before broader "always" edges
    ordered = sorted(
        edges,
        key=lambda e: 1 if parse_condition(e)[0] == "always" else 0,
    )

    def router(state: WorkflowState) -> str:
        for edge in ordered:
            if evaluate_condition(edge, state):
                return edge["target"]
        return "__end__"

    return router


def _target(edge: dict):
    return END if edge.get("target") == "__end__" else edge["target"]


def build_workflow_graph(
    nodes: list[dict],
    edges: list[dict],
    agent_map: dict[str, Agent],
    entry_node: str | None,
):
    """Build a compiled LangGraph from workflow JSON."""
    graph = StateGraph(WorkflowState)

    for node in nodes:
        agent_id = node["agent_id"]
        if agent_id not in agent_map:
            raise ValueError(f"Agent {agent_id} not found for node {node['id']}")
        graph.add_node(node["id"], build_agent_node(agent_map[agent_id]))

    conditional_by_source: dict[str, list[dict]] = defaultdict(list)
    unconditional: list[dict] = []

    for edge in edges:
        cond, _ = parse_condition(edge)
        sources_from_same = [e for e in edges if e["source"] == edge["source"]]
        if len(sources_from_same) > 1 or (cond and cond != "always"):
            conditional_by_source[edge["source"]].append(edge)
        else:
            unconditional.append(edge)

    for edge in unconditional:
        if edge["source"] not in conditional_by_source:
            graph.add_edge(edge["source"], _target(edge))

    for source, cond_edges in conditional_by_source.items():
        path_map: dict = {}
        for e in cond_edges:
            tgt = e["target"]
            path_map[tgt] = END if tgt == "__end__" else tgt
        path_map["__end__"] = END
        graph.add_conditional_edges(source, make_router(cond_edges), path_map)

    entry = entry_node or (nodes[0]["id"] if nodes else None)
    if not entry:
        raise ValueError("Workflow has no entry node")
    graph.set_entry_point(entry)

    node_ids = {n["id"] for n in nodes}
    targets = {e["target"] for e in edges if e["target"] != "__end__"}
    terminal_nodes = node_ids - targets
    for node_id in terminal_nodes:
        if not any(e["source"] == node_id for e in edges):
            graph.add_edge(node_id, END)

    return graph.compile()


async def run_single_agent_graph(agent_orm: Agent, user_message: str) -> str:
    """Build a minimal one-node LangGraph (agent → END) and return last message content."""
    graph = StateGraph(WorkflowState)
    node_id = "agent"
    graph.add_node(node_id, build_agent_node(agent_orm))
    graph.set_entry_point(node_id)
    graph.add_edge(node_id, END)
    compiled = graph.compile()
    result = await compiled.ainvoke({"messages": [HumanMessage(content=user_message)]})
    msgs = result.get("messages") or []
    if msgs:
        return message_content(msgs[-1])
    return result.get("output") or ""
