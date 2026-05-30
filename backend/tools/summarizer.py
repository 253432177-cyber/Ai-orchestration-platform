import os

from langchain_core.tools import tool
from langchain_groq import ChatGroq


@tool
def summarizer(text: str) -> str:
    """Summarize input text into 3-5 bullet points."""
    if not text.strip():
        return "Nothing to summarize."
    model = os.getenv("SUMMARIZER_MODEL", os.getenv("DEFAULT_MODEL", "openai/gpt-oss-120b"))
    llm = ChatGroq(model=model, groq_api_key=os.getenv("GROQ_API_KEY"), temperature=0)
    response = llm.invoke(
        [
            {
                "role": "system",
                "content": "Summarize the following text into 3-5 concise bullet points.",
            },
            {"role": "user", "content": text[:12000]},
        ]
    )
    return response.content if hasattr(response, "content") else str(response)
