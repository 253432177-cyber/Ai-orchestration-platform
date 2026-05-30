"""Tests for agent CRUD and validation."""
import pytest


VALID_AGENT = {
    "name": "TestBot",
    "role": "assistant",
    "system_prompt": "You are a test bot.",
    "model": "llama3-70b-8192",
    "tools": ["calculator"],
    "channels": [],
    "memory_enabled": False,
    "schedule_cron": None,
    "guardrails": {},
}


def test_create_agent(client):
    res = client.post("/agents", json=VALID_AGENT)
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "TestBot"
    assert data["model"] == "llama3-70b-8192"
    assert "id" in data
    assert "created_at" in data


def test_list_agents(client):
    client.post("/agents", json=VALID_AGENT)
    res = client.get("/agents")
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    assert len(res.json()) >= 1


def test_get_agent(client):
    create_res = client.post("/agents", json=VALID_AGENT)
    agent_id = create_res.json()["id"]
    res = client.get(f"/agents/{agent_id}")
    assert res.status_code == 200
    assert res.json()["id"] == agent_id


def test_update_agent(client):
    create_res = client.post("/agents", json=VALID_AGENT)
    agent_id = create_res.json()["id"]
    res = client.put(f"/agents/{agent_id}", json={"name": "UpdatedBot"})
    assert res.status_code == 200
    assert res.json()["name"] == "UpdatedBot"


def test_delete_agent(client):
    create_res = client.post("/agents", json=VALID_AGENT)
    agent_id = create_res.json()["id"]
    del_res = client.delete(f"/agents/{agent_id}")
    assert del_res.status_code == 204
    get_res = client.get(f"/agents/{agent_id}")
    assert get_res.status_code == 404


def test_get_nonexistent_agent(client):
    res = client.get("/agents/does-not-exist")
    assert res.status_code == 404


def test_create_agent_invalid_model(client):
    bad = {**VALID_AGENT, "model": "openai/gpt-oss-120b"}
    res = client.post("/agents", json=bad)
    assert res.status_code == 400
    assert "model" in res.json()["detail"].lower() or "invalid" in res.json()["detail"].lower()


def test_create_agent_invalid_tool(client):
    bad = {**VALID_AGENT, "tools": ["nonexistent_tool"]}
    res = client.post("/agents", json=bad)
    assert res.status_code == 400


def test_agent_with_guardrails(client):
    agent = {
        **VALID_AGENT,
        "name": "GuardedBot",
        "guardrails": {"forbidden_topics": ["violence"], "max_tokens": 512},
    }
    res = client.post("/agents", json=agent)
    assert res.status_code == 201
    assert res.json()["guardrails"]["max_tokens"] == 512


def test_agent_with_memory(client):
    agent = {**VALID_AGENT, "name": "MemBot", "memory_enabled": True}
    res = client.post("/agents", json=agent)
    assert res.status_code == 201
    assert res.json()["memory_enabled"] is True


def test_agent_with_schedule(client):
    agent = {**VALID_AGENT, "name": "ScheduledBot", "schedule_cron": "0 9 * * 1-5"}
    res = client.post("/agents", json=agent)
    assert res.status_code == 201
    assert res.json()["schedule_cron"] == "0 9 * * 1-5"
