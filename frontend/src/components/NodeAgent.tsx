import { Handle, Position, type NodeProps } from "@xyflow/react";

export type AgentNodeData = {
  label: string;
  role: string;
  model: string;
  agentId: string;
};

export default function NodeAgent({ data }: NodeProps) {
  const d = data as AgentNodeData;
  return (
    <div className="rounded-lg border-2 border-cyan-600 bg-slate-800 min-w-[160px] shadow-lg overflow-hidden">
      <div className="h-1 bg-cyan-500" />
      <div className="p-3">
        <div className="font-semibold text-sm">{d.label}</div>
        <div className="text-xs text-slate-400 mt-1">{d.role}</div>
        <div className="text-[10px] font-mono text-cyan-400 mt-2">{d.model}</div>
      </div>
      <Handle type="target" position={Position.Left} className="!bg-cyan-500" />
      <Handle type="source" position={Position.Right} className="!bg-cyan-500" />
    </div>
  );
}
