import { useEffect, useState } from "react";
import { MODELS, type Agent, type AgentPayload } from "../api/client";
const CHANNELS = ["telegram", "slack"];

type Props = {
  agent?: Agent | null;
  availableTools: string[];
  onSave: (payload: AgentPayload) => void;
  onCancel: () => void;
};

export default function AgentForm({ agent, availableTools, onSave, onCancel }: Props) {
  const [name, setName] = useState("");
  const [role, setRole] = useState("assistant");
  const [systemPrompt, setSystemPrompt] = useState("You are a helpful AI assistant.");
  const [model, setModel] = useState("llama3-70b-8192");
  const [tools, setTools] = useState<string[]>([]);
  const [channels, setChannels] = useState<string[]>([]);
  const [memory, setMemory] = useState(false);
  const [scheduleCron, setScheduleCron] = useState("");
  const [maxTokens, setMaxTokens] = useState<number | "">("");
  const [forbiddenTopics, setForbiddenTopics] = useState("");

  useEffect(() => {
    if (!agent) return;
    setName(agent.name);
    setRole(agent.role);
    setSystemPrompt(agent.system_prompt);
    setModel(agent.model);
    setTools(agent.tools || []);
    setChannels(agent.channels || []);
    setMemory(agent.memory_enabled);
    setScheduleCron(agent.schedule_cron || "");
    const g = agent.guardrails || {};
    setMaxTokens(typeof g.max_tokens === "number" ? g.max_tokens : "");
    const forbidden = g.forbidden_topics;
    setForbiddenTopics(
      Array.isArray(forbidden) ? forbidden.join(", ") : String(forbidden || ""),
    );
  }, [agent]);

  const toggle = (list: string[], item: string, setter: (v: string[]) => void) => {
    setter(list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const guardrails: Record<string, unknown> = {};
    if (maxTokens !== "") guardrails.max_tokens = Number(maxTokens);
    if (forbiddenTopics.trim()) {
      guardrails.forbidden_topics = forbiddenTopics
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
    }
    onSave({
      name,
      role,
      system_prompt: systemPrompt,
      model,
      tools,
      channels,
      memory_enabled: memory,
      schedule_cron: scheduleCron || null,
      guardrails,
    });
  };

  return (
    <form onSubmit={submit} className="space-y-4 text-sm">
      <div className="grid grid-cols-2 gap-3">
        <label className="block">
          <span className="text-slate-400">Name</span>
          <input
            className="mt-1 w-full rounded bg-slate-800 border border-slate-700 px-3 py-2"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
        </label>
        <label className="block">
          <span className="text-slate-400">Role</span>
          <input
            className="mt-1 w-full rounded bg-slate-800 border border-slate-700 px-3 py-2"
            value={role}
            onChange={(e) => setRole(e.target.value)}
          />
        </label>
      </div>

      <label className="block">
        <span className="text-slate-400">System prompt</span>
        <textarea
          className="mt-1 w-full rounded bg-slate-800 border border-slate-700 px-3 py-2 font-mono text-xs h-28"
          value={systemPrompt}
          onChange={(e) => setSystemPrompt(e.target.value)}
        />
      </label>

      <label className="block">
        <span className="text-slate-400">Model</span>
        <select
          className="mt-1 w-full rounded bg-slate-800 border border-slate-700 px-3 py-2"
          value={model}
          onChange={(e) => setModel(e.target.value)}
        >
          {MODELS.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </label>

      <div>
        <span className="text-slate-400">Tools</span>
        <div className="mt-2 flex flex-wrap gap-2">
          {availableTools.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => toggle(tools, t, setTools)}
              className={`px-3 py-1 rounded-full text-xs border ${
                tools.includes(t)
                  ? "bg-cyan-900/50 border-cyan-500 text-cyan-200"
                  : "border-slate-600 text-slate-400"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <div>
        <span className="text-slate-400">Channels</span>
        <div className="mt-2 flex flex-wrap gap-2">
          {CHANNELS.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => toggle(channels, c, setChannels)}
              className={`px-3 py-1 rounded-full text-xs border ${
                channels.includes(c)
                  ? "bg-cyan-900/50 border-cyan-500 text-cyan-200"
                  : "border-slate-600 text-slate-400"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <span className="text-slate-400">Memory</span>
        <button
          type="button"
          onClick={() => setMemory(!memory)}
          className={`w-12 h-6 rounded-full relative transition ${
            memory ? "bg-cyan-600" : "bg-slate-700"
          }`}
        >
          <span
            className={`absolute top-0.5 w-5 h-5 rounded-full bg-white transition ${
              memory ? "left-6" : "left-0.5"
            }`}
          />
        </button>
      </div>

      <label className="block">
        <span className="text-slate-400">Schedule (cron)</span>
        <input
          className="mt-1 w-full rounded bg-slate-800 border border-slate-700 px-3 py-2 font-mono text-xs"
          placeholder="0 9 * * 1-5"
          value={scheduleCron}
          onChange={(e) => setScheduleCron(e.target.value)}
        />
      </label>

      <div className="grid grid-cols-2 gap-3">
        <label className="block">
          <span className="text-slate-400">Max tokens</span>
          <input
            type="number"
            className="mt-1 w-full rounded bg-slate-800 border border-slate-700 px-3 py-2"
            value={maxTokens}
            onChange={(e) =>
              setMaxTokens(e.target.value === "" ? "" : Number(e.target.value))
            }
          />
        </label>
        <label className="block">
          <span className="text-slate-400">Forbidden topics</span>
          <input
            className="mt-1 w-full rounded bg-slate-800 border border-slate-700 px-3 py-2"
            placeholder="politics, violence"
            value={forbiddenTopics}
            onChange={(e) => setForbiddenTopics(e.target.value)}
          />
        </label>
      </div>

      <div className="flex justify-end gap-2 pt-2">
        <button
          type="button"
          onClick={onCancel}
          className="px-4 py-2 rounded border border-slate-600 text-slate-300"
        >
          Cancel
        </button>
        <button
          type="submit"
          className="px-4 py-2 rounded bg-cyan-600 hover:bg-cyan-500 text-white"
        >
          Save
        </button>
      </div>
    </form>
  );
}
