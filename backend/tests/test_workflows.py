"""Tests for workflow CRUD and execution API."""
import pytest


VALID_AGENT = {
    "name": "WFAgent",
    "role": "assistant",
    "system_prompt": "You are a workflow agent.",
    "model": "llama3-70b-8192",
    "tools": [],
    "channels": [],
    "memory_enabled": False,
    "schedule_cron": None,
    "guardrails": {},
}


@pytest.fixture()
def agent_id(client):
    res = client.post("/agents", json=VALID_AGENT)
    return res.json()["id"]


@pytest.fixture()
def workflow_payload(agent_id):
    return {
        "name": "Test Workflow",
        "description": "A test workflow",
        "nodes": [{"id": "node1", "agent_id": agent_id, "position": {"x": 0, "y": 0}}],
        "edges": [{"source": "node1", "target": "__end__", "condition": "always"}],
        "entry_node": "node1",
    }


def test_create_workflow(client, workflow_payload):
    res = client.post("/workflows", json=workflow_payload)
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "Test Workflow"
    assert len(data["nodes"]) == 1
    assert "id" in data


def test_list_workflows(client, workflow_payload):
    client.post("/workflows", json=workflow_payload)
    res = client.get("/workflows")
    assert res.status_code == 200
    assert isinstance(res.json(), list)
    assert len(res.json()) >= 1


def test_get_workflow(client, workflow_payload):
    create_res = client.post("/workflows", json=workflow_payload)
    wf_id = create_res.json()["id"]
    res = client.get(f"/workflows/{wf_id}")
    assert res.status_code == 200
    assert res.json()["id"] == wf_id


def test_update_workflow(client, workflow_payload):
    create_res = client.post("/workflows", json=workflow_payload)
    wf_id = create_res.json()["id"]
    res = client.put(f"/workflows/{wf_id}", json={"name": "Updated Workflow"})
    assert res.status_code == 200
    assert res.json()["name"] == "Updated Workflow"


def test_delete_workflow(client, workflow_payload):
    create_res = client.post("/workflows", json=workflow_payload)
    wf_id = create_res.json()["id"]
    del_res = client.delete(f"/workflows/{wf_id}")
    assert del_res.status_code == 204
    get_res = client.get(f"/workflows/{wf_id}")
    assert get_res.status_code == 404


def test_get_nonexistent_workflow(client):
    res = client.get("/workflows/does-not-exist")
    assert res.status_code == 404


def test_workflow_run_requires_nodes(client):
    """Running an empty workflow should return 400."""
    res = client.post("/workflows", json={"name": "Empty", "nodes": [], "edges": []})
    wf_id = res.json()["id"]
    run_res = client.post(f"/workflows/{wf_id}/run", json={"message": "Hello"})
    assert run_res.status_code == 400


def test_workflow_with_conditional_edge(client, agent_id):
    payload = {
        "name": "Conditional Workflow",
        "nodes": [
            {"id": "n1", "agent_id": agent_id, "position": {"x": 0, "y": 0}},
            {"id": "n2", "agent_id": agent_id, "position": {"x": 300, "y": 0}},
        ],
        "edges": [
            {"source": "n1", "target": "n2", "condition": "if_output_contains", "value": "ok"},
            {"source": "n1", "target": "__end__", "condition": "always"},
            {"source": "n2", "target": "__end__", "condition": "always"},
        ],
        "entry_node": "n1",
    }
    res = client.post("/workflows", json=payload)
    assert res.status_code == 201
    assert len(res.json()["edges"]) == 3


def test_list_workflow_runs_empty(client, workflow_payload):
    create_res = client.post("/workflows", json=workflow_payload)
    wf_id = create_res.json()["id"]
    runs_res = client.get(f"/workflows/{wf_id}/runs")
    assert runs_res.status_code == 200
    assert runs_res.json() == []
