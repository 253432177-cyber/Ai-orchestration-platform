import { Bot, GitBranch, MessageSquare, Activity } from "lucide-react";
import { NavLink, Route, Routes } from "react-router-dom";
import AgentsPage from "./pages/AgentsPage";
import MessagesPage from "./pages/MessagesPage";
import MonitorPage from "./pages/MonitorPage";
import WorkflowPage from "./pages/WorkflowPage";

const nav = [
  { to: "/", label: "Agents", icon: Bot },
  { to: "/workflows", label: "Workflows", icon: GitBranch },
  { to: "/monitor", label: "Monitor", icon: Activity },
  { to: "/messages", label: "Messages", icon: MessageSquare },
];

export default function App() {
  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 flex flex-col">
      <header className="h-14 border-b border-slate-800 flex items-center px-4 gap-6 shrink-0">
        <span className="font-semibold text-cyan-400">Agent Orchestrator</span>
        <nav className="flex gap-1">
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm transition ${
                  isActive
                    ? "bg-cyan-600/20 text-cyan-300"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800"
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main className="flex-1 overflow-hidden">
        <Routes>
          <Route path="/" element={<AgentsPage />} />
          <Route path="/workflows" element={<WorkflowPage />} />
          <Route path="/monitor" element={<MonitorPage />} />
          <Route path="/messages" element={<MessagesPage />} />
        </Routes>
      </main>
    </div>
  );
}
