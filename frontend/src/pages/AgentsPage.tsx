import { useCallback, useEffect, useState } from "react";
import AgentCard from "../components/AgentCard";
import AgentForm from "../components/AgentForm";
import {
  type Agent,
  type AgentPayload,
  agentsApi,
  toolsApi,
} from "../api/client";

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tools, setTools] = useState<string[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Agent | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    const [a, t] = await Promise.all([agentsApi.list(), toolsApi.list()]);
    setAgents(a.data);
    setTools(t.data);
    setLoading(false);
  }, []);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const openCreate = () => {
    setEditing(null);
    setModalOpen(true);
  };

  const openEdit = (agent: Agent) => {
    setEditing(agent);
    setModalOpen(true);
  };

  const handleSave = async (payload: AgentPayload) => {
    if (editing) {
      await agentsApi.update(editing.id, payload);
    } else {
      await agentsApi.create(payload);
    }
    setModalOpen(false);
    await fetchAll();
  };

  const handleDelete = async (agent: Agent) => {
    if (!confirm(`Delete agent "${agent.name}"?`)) return;
    await agentsApi.delete(agent.id);
    await fetchAll();
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Agents</h1>
        <button
          onClick={openCreate}
          className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-sm font-medium"
        >
          New Agent
        </button>
      </div>

      {loading ? (
        <p className="text-slate-400">Loading…</p>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {agents.map((a) => (
            <AgentCard
              key={a.id}
              agent={a}
              onEdit={() => openEdit(a)}
              onDelete={() => handleDelete(a)}
            />
          ))}
        </div>
      )}

      {modalOpen && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-xl w-full max-w-lg max-h-[90vh] overflow-y-auto p-6">
            <h2 className="text-lg font-semibold mb-4">
              {editing ? "Edit Agent" : "New Agent"}
            </h2>
            <AgentForm
              agent={editing}
              availableTools={tools}
              onSave={handleSave}
              onCancel={() => setModalOpen(false)}
            />
          </div>
        </div>
      )}
    </div>
  );
}
