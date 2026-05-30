import { useCallback, useMemo, useState } from "react";
import type { LogEvent } from "../hooks/useWebSocket";
import { useWebSocket } from "../hooks/useWebSocket";

export default function MonitorPage() {
  const [events, setEvents] = useState<LogEvent[]>([]);
  const [typeFilter, setTypeFilter] = useState("");
  const [search, setSearch] = useState("");

  useWebSocket(
    useCallback((event: LogEvent) => {
      setEvents((prev) => [event, ...prev].slice(0, 500));
    }, []),
  );

  const filtered = useMemo(() => {
    return events.filter((e) => {
      if (typeFilter && e.type !== typeFilter) return false;
      if (search && !(e.content || "").toLowerCase().includes(search.toLowerCase()))
        return false;
      return true;
    });
  }, [events, typeFilter, search]);

  const activeRuns = events.filter(
    (e) => e.type === "workflow_status" && e.status === "running",
  ).length;
  const totalMessages = events.filter((e) => e.type === "agent_message").length;
  const totalTokens = events
    .filter((e) => e.type === "token")
    .reduce((sum, e) => sum + (e.content?.length || 0), 0);

  const rowColor = (type: string) => {
    if (type === "agent_message") return "border-l-cyan-500";
    if (type === "tool_call") return "border-l-amber-500";
    if (type === "token") return "border-l-slate-500";
    if (type === "workflow_status") return "border-l-emerald-500";
    return "border-l-slate-700";
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Monitor</h1>

      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="rounded-xl border border-slate-700 bg-slate-800/50 p-4">
          <div className="text-slate-400 text-sm">Active Runs</div>
          <div className="text-3xl font-bold mt-1">{activeRuns}</div>
        </div>
        <div className="rounded-xl border border-slate-700 bg-slate-800/50 p-4">
          <div className="text-slate-400 text-sm">Total Messages</div>
          <div className="text-3xl font-bold mt-1">{totalMessages}</div>
        </div>
        <div className="rounded-xl border border-slate-700 bg-slate-800/50 p-4">
          <div className="text-slate-400 text-sm">Token Chars (stream)</div>
          <div className="text-3xl font-bold mt-1">{totalTokens}</div>
        </div>
      </div>

      <div className="flex gap-3 mb-4">
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded px-3 py-1.5 text-sm"
        >
          <option value="">All types</option>
          <option value="agent_message">agent_message</option>
          <option value="tool_call">tool_call</option>
          <option value="token">token</option>
          <option value="workflow_status">workflow_status</option>
        </select>
        <input
          placeholder="Search content…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="flex-1 bg-slate-800 border border-slate-700 rounded px-3 py-1.5 text-sm"
        />
      </div>

      <div className="rounded-xl border border-slate-700 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-800 text-slate-400 text-left">
            <tr>
              <th className="px-3 py-2">Time</th>
              <th className="px-3 py-2">Agent</th>
              <th className="px-3 py-2">Type</th>
              <th className="px-3 py-2">Content</th>
              <th className="px-3 py-2">Tokens</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((ev, i) => (
              <tr
                key={i}
                className={`border-t border-slate-800 border-l-4 ${rowColor(ev.type)}`}
              >
                <td className="px-3 py-2 font-mono text-xs text-slate-500 whitespace-nowrap">
                  {ev.timestamp?.slice(11, 19) || "—"}
                </td>
                <td className="px-3 py-2">{ev.agent || "—"}</td>
                <td className="px-3 py-2 font-mono text-xs">{ev.type}</td>
                <td className="px-3 py-2 max-w-md truncate">{ev.content}</td>
                <td className="px-3 py-2 font-mono text-xs">
                  {ev.tokens ?? (ev.type === "token" ? ev.content?.length : "—")}
                </td>
              </tr>
            ))}
            {!filtered.length && (
              <tr>
                <td colSpan={5} className="px-3 py-8 text-center text-slate-500">
                  Waiting for events…
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
