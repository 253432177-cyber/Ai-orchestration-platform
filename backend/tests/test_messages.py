"""Tests for message history and conversation endpoints."""


def test_list_messages_empty(client):
    res = client.get("/messages")
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_list_conversations_empty(client):
    res = client.get("/messages/conversations")
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_tools_endpoint(client):
    res = client.get("/tools")
    assert res.status_code == 200
    tools = res.json()
    assert isinstance(tools, list)
    assert "calculator" in tools
    assert "web_search" in tools
    assert "summarizer" in tools
    assert "send_message" in tools
