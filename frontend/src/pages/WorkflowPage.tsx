import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  addEdge,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useCallback, useEffect, useMemo, useState } from "react";
import NodeAgent, { type AgentNodeData } from "../components/NodeAgent";
import type { LogEvent } from "../hooks/useWebSocket";
import { useWebSocket } from "../hooks/useWebSocket";
import {
  type Agent,
  type Workflow,
  type WorkflowRun,
  agentsApi,
  workflowsApi,
} from "../api/client";

const nodeTypes = { agentNode: NodeAgent };

const statusColor = (s: string) => {
  if (s === "completed") return "text-emerald-400";
  if (s === "failed") return "text-red-400";
  if (s === "running") return "text-amber-400";
  return "text-slate-400";
};

export default function WorkflowPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [workflowId, setWorkflowId] = useState<string | null>(null);
  const [workflowName, setWorkflowName] = useState("My Workflow");
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [selectedEdge, setSelectedEdge] = useState<Edge | null>(null);
  const [edgeCondition, setEdgeCondition] = useState("always");
  const [edgeContains, setEdgeContains] = useState("");
  const [runLogs, setRunLogs] = useState<LogEvent[]>([]);
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [runsHistory, setRunsHistory] = useState<WorkflowRun[]>([]);
  const [runsOpen, setRunsOpen] = useState(false);

  const onWsEvent = useCallback(
    (event: LogEvent) => {
      if (activeRunId && event.run_id && event.run_id !== activeRunId) return;
      setRunLogs((prev) => [event, ...prev].slice(0, 200));
    },
    [activeRunId],
  );
  useWebSocket(onWsEvent);

  const loadRuns = useCallback(async (wfId: string) => {
    const res = await workflowsApi.listRuns(wfId);
    setRunsHistory(res.data);
  }, []);

  const load = useCallback(async () => {
    const [a, w] = await Promise.all([agentsApi.list(), workflowsApi.list()]);
    setAgents(a.data);
    setWorkflows(w.data);
    if (w.data.length && !workflowId) {
      setWorkflowId(w.data[0].id);
      hydrateWorkflow(w.data[0], a.data);
      loadRuns(w.data[0].id);
    }
  }, [workflowId, loadRuns]);

  useEffect(() => {
    load();
  }, []);

  const hydrateWorkflow = (wf: Workflow, agentList: Agent[]) => {
    setWorkflowName(wf.name);
    setNodes(
      (wf.nodes || []).map((n, i) => {
        const agent = agentList.find((a) => a.id === n.agent_id);
        return {
          id: n.id,
          type: "agentNode",
          position: n.position || { x: 100 + i * 220, y: 100 },
          data: {
            label: agent?.name || n.id,
            role: agent?.role || "",
            model: agent?.model || "",
            agentId: n.agent_id,
          } satisfies AgentNodeData,
        };
      }),
    );
    setEdges(
      (wf.edges || [])
        .filter((e) => e.target !== "__end__")
        .map((e) => ({
          id: `${e.source}-${e.target}`,
          source: e.source,
          target: e.target,
          label: e.condition || "always",
          data: { condition: e.condition, value: e.value },
        })),
    );
  };

  const onConnect = useCallback(
    (params: Connection) =>
      setEdges((eds) =>
        addEdge({ ...params, label: "always", data: { condition: "always" } }, eds),
      ),
    [setEdges],
  );

  const onDragStart = (e: React.DragEvent, agent: Agent) => {
    e.dataTransfer.setData("agent", JSON.stringify(agent));
    e.dataTransfer.effectAllowed = "move";
  };

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      const raw = e.dataTransfer.getData("agent");
      if (!raw) return;
      const agent: Agent = JSON.parse(raw);
      const id = `${agent.name.toLowerCase().replace(/\s+/g, "_")}_${Date.now()}`;
      const bounds = (e.target as HTMLElement).closest(".react-flow")?.getBoundingClientRect();
      const x = bounds ? e.clientX - bounds.left - 80 : 100;
      const y = bounds ? e.clientY - bounds.top - 40 : 100;
      setNodes((nds) => [
        ...nds,
        {
          id,
          type: "agentNode",
          position: { x, y },
          data: {
            label: agent.name,
            role: agent.role,
            model: agent.model,
            agentId: agent.id,
          } satisfies AgentNodeData,
        },
      ]);
    },
    [setNodes],
  );

  const onDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  };

  const buildPayload = () => {
    const wfNodes = nodes.map((n) => ({
      id: n.id,
      agent_id: (n.data as AgentNodeData).agentId,
      position: n.position,
    }));
    const wfEdges = edges.map((e) => ({
      source: e.source,
      target: e.target,
      condition: (e.data as { condition?: string })?.condition || "always",
      value: (e.data as { value?: string })?.value,
    }));
    if (wfNodes.length) {
      const last = wfNodes[wfNodes.length - 1].id;
      wfEdges.push({ source: last, target: "__end__", condition: "always" });
    }
    return {
      name: workflowName,
      nodes: wfNodes,
      edges: wfEdges,
      entry_node: wfNodes[0]?.id,
    };
  };

  const handleSave = async () => {
    const payload = buildPayload();
    if (workflowId) {
      await workflowsApi.update(workflowId, payload);
    } else {
      const res = await workflowsApi.create(payload);
      setWorkflowId(res.data.id);
    }
    await load();
  };

  const handleRun = async () => {
    if (!workflowId) {
      alert("Save the workflow first.");
      return;
    }
    const message = prompt("Initial message for the workflow:");
    if (!message) return;
    setRunLogs([]);
    setDrawerOpen(true);
    setRunsOpen(false);
    const res = await workflowsApi.run(workflowId, message);
    setActiveRunId(res.data.run_id);
    // Reload runs history after a moment
    setTimeout(() => loadRuns(workflowId), 1000);
  };

  const loadTemplate = async (name: string) => {
    const wf = workflows.find((w) => w.name === name);
    if (wf) {
      setWorkflowId(wf.id);
      hydrateWorkflow(wf, agents);
      loadRuns(wf.id);
    }
  };

  const applyEdgeCondition = () => {
    if (!selectedEdge) return;
    setEdges((eds) =>
      eds.map((e) =>
        e.id === selectedEdge.id
          ? {
              ...e,
              label:
                edgeCondition === "if_output_contains"
                  ? `contains:${edgeContains}`
                  : edgeCondition,
              data: {
                condition: edgeCondition,
                value: edgeContains,
              },
            }
          : e,
      ),
    );
    setSelectedEdge(null);
  };

  const flowProps = useMemo(() => ({ nodeTypes }), []);

  return (
    <div className="flex h-[calc(100vh-3.5rem)]">
      {/* Left sidebar */}
      <aside className="w-56 border-r border-slate-800 p-3 flex flex-col gap-3 bg-slate-900/80 shrink-0">
        <h2 className="text-sm font-semibold text-slate-300">Agents</h2>
        <div className="flex-1 overflow-y-auto space-y-2">
          {agents.map((a) => (
            <div
              key={a.id}
              draggable
              onDragStart={(e) => onDragStart(e, a)}
              className="text-xs p-2 rounded border border-slate-700 bg-slate-800 cursor-grab hover:border-cyan-600 select-none"
            >
              <div className="font-medium">{a.name}</div>
              <div className="text-slate-500 mt-0.5">{a.role}</div>
            </div>
          ))}
        </div>

        <select
          className="text-xs bg-slate-800 border border-slate-700 rounded px-2 py-1"
          onChange={(e) => loadTemplate(e.target.value)}
          defaultValue=""
        >
          <option value="" disabled>
            Load template
          </option>
          <option value="Research & Summarize">Research & Summarize</option>
          <option value="Triage & Respond">Triage & Respond</option>
        </select>

        <input
          className="text-xs bg-slate-800 border border-slate-700 rounded px-2 py-1"
          value={workflowName}
          onChange={(e) => setWorkflowName(e.target.value)}
        />

        <button
          onClick={handleSave}
          className="text-xs py-2 rounded bg-slate-700 hover:bg-slate-600"
        >
          Save
        </button>
        <button
          onClick={handleRun}
          className="text-xs py-2 rounded bg-cyan-600 hover:bg-cyan-500"
        >
          ▶ Run
        </button>
        <button
          onClick={() => {
            setRunsOpen(!runsOpen);
            setDrawerOpen(false);
            if (!runsOpen && workflowId) loadRuns(workflowId);
          }}
          className="text-xs py-2 rounded bg-slate-700 hover:bg-slate-600"
        >
          {runsOpen ? "Hide" : "Run History"}
        </button>

        {workflows.length > 0 && (
          <select
            className="text-xs bg-slate-800 border border-slate-700 rounded px-2 py-1"
            value={workflowId || ""}
            onChange={(e) => {
              const wf = workflows.find((w) => w.id === e.target.value);
              if (wf) {
                setWorkflowId(wf.id);
                hydrateWorkflow(wf, agents);
                loadRuns(wf.id);
              }
            }}
          >
            {workflows.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name}
              </option>
            ))}
          </select>
        )}
      </aside>

      {/* Canvas */}
      <div className="flex-1 relative" onDrop={onDrop} onDragOver={onDragOver}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onEdgeClick={(_, edge) => {
            setSelectedEdge(edge);
            const d = edge.data as { condition?: string; value?: string };
            setEdgeCondition(d?.condition || "always");
            setEdgeContains(d?.value || "");
          }}
          nodeTypes={flowProps.nodeTypes}
          fitView
        >
          <Background />
          <Controls />
          <MiniMap />
        </ReactFlow>

        {/* Edge condition editor */}
        {selectedEdge && (
          <div className="absolute top-4 left-1/2 -translate-x-1/2 bg-slate-900 border border-slate-600 rounded-lg p-3 shadow-xl z-10 text-xs flex gap-2 items-end">
            <div>
              <div className="text-slate-400 mb-1">Condition</div>
              <select
                value={edgeCondition}
                onChange={(e) => setEdgeCondition(e.target.value)}
                className="bg-slate-800 border border-slate-700 rounded px-2 py-1"
              >
                <option value="always">always</option>
                <option value="if_error">if_error</option>
                <option value="if_output_contains">if_output_contains</option>
              </select>
            </div>
            {edgeCondition === "if_output_contains" && (
              <div>
                <div className="text-slate-400 mb-1">Keyword</div>
                <input
                  className="bg-slate-800 border border-slate-700 rounded px-2 py-1 w-28"
                  placeholder="keyword"
                  value={edgeContains}
                  onChange={(e) => setEdgeContains(e.target.value)}
                />
              </div>
            )}
            <button onClick={applyEdgeCondition} className="px-3 py-1 bg-cyan-600 rounded">
              Apply
            </button>
            <button onClick={() => setSelectedEdge(null)} className="px-3 py-1 border border-slate-600 rounded">
              ✕
            </button>
          </div>
        )}
      </div>

      {/* Live run drawer */}
      {drawerOpen && (
        <aside className="w-80 border-l border-slate-800 bg-slate-900/95 p-3 flex flex-col">
          <div className="flex justify-between items-center mb-2">
            <h3 className="text-sm font-semibold">Live Run</h3>
            <button onClick={() => setDrawerOpen(false)} className="text-slate-400 text-xs hover:text-slate-200">
              ✕
            </button>
          </div>
          <p className="text-[10px] font-mono text-slate-500 mb-2">run: {activeRunId}</p>
          <div className="flex-1 overflow-y-auto space-y-2 font-mono text-[11px]">
            {runLogs.map((ev, i) => (
              <div key={i} className="border-b border-slate-800 pb-1">
                <div className="flex gap-2">
                  <span className={`font-medium ${
                    ev.type === "workflow_status" ? "text-emerald-400" :
                    ev.type === "tool_call" ? "text-amber-400" :
                    ev.type === "token" ? "text-slate-500" : "text-cyan-400"
                  }`}>[{ev.type}]</span>
                  {ev.agent && <span className="text-slate-400">{ev.agent}</span>}
                </div>
                <div className="text-slate-300 mt-0.5 break-words">{ev.content}</div>
              </div>
            ))}
            {!runLogs.length && (
              <div className="text-slate-500 text-center pt-8">Waiting for events…</div>
            )}
          </div>
        </aside>
      )}

      {/* Run history drawer */}
      {runsOpen && (
        <aside className="w-80 border-l border-slate-800 bg-slate-900/95 p-3 flex flex-col">
          <div className="flex justify-between items-center mb-3">
            <h3 className="text-sm font-semibold">Run History</h3>
            <button onClick={() => setRunsOpen(false)} className="text-slate-400 text-xs hover:text-slate-200">
              ✕
            </button>
          </div>
          <div className="flex-1 overflow-y-auto space-y-2">
            {runsHistory.map((run) => (
              <div
                key={run.id}
                className="border border-slate-700 rounded p-2 text-xs"
              >
                <div className="flex justify-between items-center">
                  <span className={`font-semibold ${statusColor(run.status)}`}>
                    {run.status}
                  </span>
                  <span className="text-slate-500 font-mono text-[10px]">
                    {run.started_at.slice(11, 19)}
                  </span>
                </div>
                <div className="font-mono text-[10px] text-slate-600 truncate mt-1">
                  {run.id}
                </div>
                {run.result?.output && (
                  <div className="mt-1 text-slate-400 truncate">
                    {String(run.result.output).slice(0, 80)}
                  </div>
                )}
              </div>
            ))}
            {!runsHistory.length && (
              <div className="text-slate-500 text-center pt-8 text-xs">No runs yet</div>
            )}
          </div>
        </aside>
      )}
    </div>
  );
}
