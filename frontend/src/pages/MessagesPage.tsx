import { useCallback, useEffect, useRef, useState } from "react";
import { type Conversation, type Message, messagesApi } from "../api/client";

export default function MessagesPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selected, setSelected] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadConversations = useCallback(async () => {
    const res = await messagesApi.conversations();
    setConversations(res.data);
  }, []);

  useEffect(() => {
    loadConversations();
    const t = setInterval(loadConversations, 5000);
    return () => clearInterval(t);
  }, [loadConversations]);

  useEffect(() => {
    if (!selected) {
      setMessages([]);
      return;
    }
    messagesApi
      .list({ channel: selected.channel })
      .then((res) => {
        const filtered = res.data.filter(
          (m) => m.external_user_id === selected.external_user_id,
        );
        setMessages(filtered.reverse());
      });
  }, [selected]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="flex h-[calc(100vh-3.5rem)]">
      <aside className="w-72 border-r border-slate-800 overflow-y-auto">
        <div className="p-3 border-b border-slate-800">
          <h2 className="font-semibold text-sm">Conversations</h2>
        </div>
        {conversations.map((c) => (
          <button
            key={`${c.channel}-${c.external_user_id}`}
            onClick={() => setSelected(c)}
            className={`w-full text-left p-3 border-b border-slate-800 hover:bg-slate-800/50 ${
              selected?.external_user_id === c.external_user_id &&
              selected?.channel === c.channel
                ? "bg-slate-800"
                : ""
            }`}
          >
            <div className="flex items-center gap-2">
              <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-slate-700 text-cyan-300">
                {c.channel}
              </span>
              <span className="text-xs text-slate-400 truncate font-mono">
                {c.external_user_id}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-1 truncate">{c.last_content}</p>
            <p className="text-[10px] text-slate-600 mt-1">{c.count} messages</p>
          </button>
        ))}
        {!conversations.length && (
          <p className="p-4 text-sm text-slate-500">No conversations yet.</p>
        )}
      </aside>

      <main className="flex-1 flex flex-col">
        {selected ? (
          <>
            <div className="p-3 border-b border-slate-800 text-sm">
              <span className="text-slate-400">Chat with </span>
              <span className="font-mono">{selected.external_user_id}</span>
              <span className="ml-2 text-xs text-cyan-400">#{selected.channel}</span>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {messages.map((m) => {
                const isUser = m.role === "user";
                return (
                  <div
                    key={m.id}
                    className={`flex ${isUser ? "justify-end" : "justify-start"}`}
                  >
                    <div
                      className={`max-w-[70%] rounded-xl px-4 py-2 text-sm ${
                        isUser
                          ? "bg-slate-700 text-slate-100"
                          : "bg-cyan-950/60 border border-cyan-900 text-cyan-50"
                      }`}
                    >
                      {!isUser && (
                        <div className="text-[10px] text-cyan-400 mb-1">agent</div>
                      )}
                      {m.content}
                    </div>
                  </div>
                );
              })}
              <div ref={bottomRef} />
            </div>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center text-slate-500">
            Select a conversation
          </div>
        )}
      </main>
    </div>
  );
}
