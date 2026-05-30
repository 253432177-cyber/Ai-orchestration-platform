import axios from "axios";

export const MODELS = [
  "llama3-70b-8192",
  "llama3-8b-8192",
  "llama-3.1-70b-versatile",
  "llama-3.1-8b-instant",
  "mixtral-8x7b-32768",
  "gemma2-9b-it",
];

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "http://localhost:8000",
  headers: { "Content-Type": "application/json" },
});

export type Agent = {
  id: string;
  name: string;
  role: string;
  system_prompt: string;
  model: string;
  tools: string[];
  channels: string[];
  memory_enabled: boolean;
  schedule_cron?: string | null;
  guardrails: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type WorkflowNode = {
  id: string;
  agent_id: string;
  position?: { x: number; y: number };
  data?: Record<string, unknown>;
};

export type WorkflowEdge = {
  source: string;
  target: string;
  condition?: string;
  value?: string;
  contains?: string;
};

export type Workflow = {
  id: string;
  name: string;
  description?: string | null;
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  entry_node?: string | null;
  created_at: string;
};

export type WorkflowRun = {
  id: string;
  workflow_id: string;
  status: string;
  started_at: string;
  finished_at?: string | null;
  result?: Record<string, unknown> | null;
};

export type Message = {
  id: string;
  agent_id?: string | null;
  workflow_run_id?: string | null;
  role: string;
  content: string;
  channel?: string | null;
  external_user_id?: string | null;
  timestamp: string;
};

export type Conversation = {
  channel: string;
  external_user_id: string;
  last_at: string;
  count: number;
  last_content?: string | null;
};

export type AgentPayload = {
  name: string;
  role: string;
  system_prompt: string;
  model: string;
  tools: string[];
  channels: string[];
  memory_enabled: boolean;
  schedule_cron?: string | null;
  guardrails: Record<string, unknown>;
};

export const agentsApi = {
  list: () => api.get<Agent[]>("/agents"),
  get: (id: string) => api.get<Agent>(`/agents/${id}`),
  create: (payload: AgentPayload) => api.post<Agent>("/agents", payload),
  update: (id: string, payload: Partial<AgentPayload>) =>
    api.put<Agent>(`/agents/${id}`, payload),
  delete: (id: string) => api.delete(`/agents/${id}`),
  test: (id: string, message: string) =>
    api.post<{ response: string; agent_id: string }>(`/agents/${id}/test`, {
      message,
    }),
};

export const workflowsApi = {
  list: () => api.get<Workflow[]>("/workflows"),
  get: (id: string) => api.get<Workflow>(`/workflows/${id}`),
  create: (payload: Partial<Workflow>) => api.post<Workflow>("/workflows", payload),
  update: (id: string, payload: Partial<Workflow>) =>
    api.put<Workflow>(`/workflows/${id}`, payload),
  delete: (id: string) => api.delete(`/workflows/${id}`),
  run: (id: string, message: string) =>
    api.post<{ run_id: string; status: string }>(`/workflows/${id}/run`, {
      message,
    }),
  listRuns: (id: string) => api.get<WorkflowRun[]>(`/workflows/${id}/runs`),
  getRun: (runId: string) => api.get<WorkflowRun>(`/workflows/runs/${runId}`),
  getRunMessages: (runId: string) =>
    api.get<Message[]>(`/workflows/runs/${runId}/messages`),
};

export const messagesApi = {
  list: (params?: { agent_id?: string; run_id?: string; channel?: string }) =>
    api.get<Message[]>("/messages", { params }),
  conversations: () => api.get<Conversation[]>("/messages/conversations"),
};

export const toolsApi = {
  list: () => api.get<string[]>("/tools"),
};

export function wsLogsUrl(): string {
  const base = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
  return base.replace(/^http/, "ws") + "/ws/logs";
}
