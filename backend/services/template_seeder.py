from sqlalchemy.orm import Session

from backend.models.agent import Agent
from backend.models.workflow import Workflow

DEFAULT_MODEL = "llama3-70b-8192"


def seed_templates(db: Session) -> None:
    if db.query(Workflow).count() > 0:
        return

    researcher = Agent(
        name="Researcher",
        role="researcher",
        system_prompt=(
            "You are a research agent. Use the web_search tool to find accurate, "
            "up-to-date information. Return structured findings with sources."
        ),
        model=DEFAULT_MODEL,
        tools=["web_search"],
        channels=[],
    )
    summarizer_agent = Agent(
        name="Summarizer",
        role="summarizer",
        system_prompt=(
            "You condense research into exactly 5 clear bullet points. "
            "Be concise and factual. Always start each point with '•'."
        ),
        model=DEFAULT_MODEL,
        tools=["summarizer"],
        channels=[],
    )
    triage = Agent(
        name="Triage",
        role="triage",
        system_prompt=(
            "Classify the user message. Reply with ONLY the single word 'simple' or 'complex'. "
            "Use 'complex' for technical, multi-step, or domain-specific questions."
        ),
        model=DEFAULT_MODEL,
        tools=[],
        channels=[],
    )
    expert = Agent(
        name="Expert",
        role="expert",
        system_prompt=(
            "You are a domain expert. Provide detailed, accurate answers using tools when needed. "
            "Use web_search for current facts and calculator for any math."
        ),
        model=DEFAULT_MODEL,
        tools=["web_search", "calculator"],
        channels=[],
    )
    formatter = Agent(
        name="Formatter",
        role="formatter",
        system_prompt=(
            "Format the previous agent output into a clean, user-friendly response "
            "with headings and bullet points where appropriate. Keep it concise."
        ),
        model=DEFAULT_MODEL,
        tools=[],
        channels=[],
    )
    db.add_all([researcher, summarizer_agent, triage, expert, formatter])
    db.flush()

    research_wf = Workflow(
        name="Research & Summarize",
        description="Search the web then summarize into bullet points.",
        entry_node="researcher",
        nodes=[
            {"id": "researcher", "agent_id": researcher.id, "position": {"x": 50, "y": 150}},
            {"id": "summarizer", "agent_id": summarizer_agent.id, "position": {"x": 350, "y": 150}},
        ],
        edges=[
            {"source": "researcher", "target": "summarizer", "condition": "always"},
            {"source": "summarizer", "target": "__end__", "condition": "always"},
        ],
    )

    triage_wf = Workflow(
        name="Triage & Respond",
        description="Route simple vs complex queries through expert formatting.",
        entry_node="triage",
        nodes=[
            {"id": "triage", "agent_id": triage.id, "position": {"x": 50, "y": 150}},
            {"id": "expert", "agent_id": expert.id, "position": {"x": 350, "y": 50}},
            {"id": "formatter", "agent_id": formatter.id, "position": {"x": 650, "y": 150}},
        ],
        edges=[
            {
                "source": "triage",
                "target": "expert",
                "condition": "if_output_contains",
                "value": "complex",
            },
            {"source": "triage", "target": "formatter", "condition": "always"},
            {"source": "expert", "target": "formatter", "condition": "always"},
            {"source": "formatter", "target": "__end__", "condition": "always"},
        ],
    )

    db.add_all([research_wf, triage_wf])
    db.commit()
