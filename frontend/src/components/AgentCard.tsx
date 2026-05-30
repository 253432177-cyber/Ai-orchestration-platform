import { useState } from "react";
import { type Agent, agentsApi } from "../api/client";

type Props = {
  agent: Agent;
  onEdit: () => void;
  onDelete: () => void;
};

export default function AgentCard({ agent, onEdit, onDelete }: Props) {
  const [testOpen, setTestOpen] = useState(false);
  const [testMsg, setTestMsg] = useState("");
  const [testReply, setTestReply] = useState<string | null>(null);
  const [testing, setTesting] = useState(false);

  const runTest = async () => {
    if (!testMsg.trim()) return;
    setTesting(true);
    setTestReply(null);
    try {
      const res = await agentsApi.test(agent.id, testMsg);
      setTestReply(res.data.response);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e);
      setTestReply("Error: " + msg);
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="rounded-xl border border-slate-700 bg-slate-800/50 p-4 flex flex-col gap-3">
      <div className="flex justify-between items-start">
        <h3 className="text-lg font-semibold">{agent.name}</h3>
        <span className="text-xs px-2 py-0.5 rounded bg-slate-700 text-slate-300">
          {agent.role}
        </span>
      </div>
      <span className="text-xs font-mono text-cyan-400 w-fit px-2 py-0.5 rounded bg-cyan-950/50">
        {agent.model}
      </span>

      {/* Channels */}
      {(agent.channels || []).length > 0 && (
        <div className="flex flex-wrap gap-1">
          {agent.channels.map((c) => (
            <span
              key={c}
              className="text-[10px] px-2 py-0.5 rounded bg-emerald-900/50 text-emerald-300 border border-emerald-800"
            >
              {c}
            </span>
          ))}
        </div>
      )}

      {/* Tools */}
      <div className="flex flex-wrap gap-1">
        {(agent.tools || []).map((t) => (
          <span key={t} className="text-[10px] px-2 py-0.5 rounded bg-slate-700 text-slate-300">
            {t}
          </span>
        ))}
        {!agent.tools?.length && (
          <span className="text-xs text-slate-500">No tools</span>
        )}
      </div>

      {/* Badges row */}
      <div className="flex gap-2 flex-wrap">
        {agent.memory_enabled && (
          <span className="text-[10px] px-2 py-0.5 rounded bg-violet-900/50 text-violet-300 border border-violet-800">
            memory
          </span>
        )}
        {agent.schedule_cron && (
          <span className="text-[10px] px-2 py-0.5 rounded bg-amber-900/50 text-amber-300 border border-amber-800 font-mono">
            ⏱ {agent.schedule_cron}
          </span>
        )}
        {agent.guardrails && Object.keys(agent.guardrails).length > 0 && (
          <span className="text-[10px] px-2 py-0.5 rounded bg-red-900/50 text-red-300 border border-red-800">
            guardrails
          </span>
        )}
      </div>

      <div className="flex gap-2 mt-auto pt-2">
        <button
          onClick={() => { setTestOpen(!testOpen); setTestReply(null); }}
          className="flex-1 text-sm py-1.5 rounded border border-cyan-700 text-cyan-300 hover:bg-cyan-900/40"
        >
          Test
        </button>
        <button
          onClick={onEdit}
          className="flex-1 text-sm py-1.5 rounded border border-slate-600 hover:bg-slate-700"
        >
          Edit
        </button>
        <button
          onClick={onDelete}
          className="flex-1 text-sm py-1.5 rounded border border-red-800 text-red-300 hover:bg-red-950/50"
        >
          Delete
        </button>
      </div>

      {testOpen && (
        <div className="border-t border-slate-700 pt-3 flex flex-col gap-2">
          <div className="flex gap-2">
            <input
              className="flex-1 text-xs bg-slate-900 border border-slate-600 rounded px-2 py-1.5"
              placeholder="Send a test message…"
              value={testMsg}
              onChange={(e) => setTestMsg(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && runTest()}
            />
            <button
              onClick={runTest}
              disabled={testing}
              className="px-3 py-1.5 text-xs rounded bg-cyan-700 hover:bg-cyan-600 disabled:opacity-50"
            >
              {testing ? "…" : "Send"}
            </button>
          </div>
          {testReply !== null && (
            <div className="bg-slate-900/80 border border-slate-700 rounded p-2 text-xs text-slate-300 whitespace-pre-wrap max-h-40 overflow-y-auto">
              {testReply}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
