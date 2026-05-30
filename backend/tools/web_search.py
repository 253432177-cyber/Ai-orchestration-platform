from langchain_core.tools import tool


@tool
def web_search(query: str) -> str:
    """Search the web using DuckDuckGo and return the top 5 results."""
    try:
        from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        if not results:
            return "No results found."
        blocks = []
        for r in results:
            title = r.get("title", "N/A")
            body = r.get("body", "")
            url = r.get("href", r.get("link", ""))
            blocks.append(f"{title}\n{body}\n{url}")
        return "\n\n".join(blocks)
    except Exception as exc:
        return f"Search failed: {exc}"
