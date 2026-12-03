import { useCallback, useEffect, useRef, useState } from "react";
import { Bot, Cpu, FileText, Send, Sparkles, Trash2, User } from "lucide-react";
import api from "../api/client";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import { useToast } from "../context/ToastContext";
import { getErrorMessage } from "../utils/format";

const AGENT_LABELS = {
  expense_agent: "Expense Analysis Agent",
  budget_agent: "Budget Planning Agent",
  savings_agent: "Savings Goal Agent",
  rag_agent: "Knowledge RAG Agent",
  financial_advisor_agent: "Financial Advisor Agent",
};

const QUICK_PROMPTS = [
  "Analyze my top expense categories and any unusual spending",
  "Check my budget utilization and suggest monthly limits",
  "How much do I need to save monthly to reach my savings goals?",
  "Explain the 50/30/20 budgeting rule",
  "What does my uploaded PDF document say?",
];

export default function AssistantPage() {
  const toast = useToast();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const endRef = useRef(null);

  const loadHistory = useCallback(async () => {
    try {
      const res = await api.get("/ai/history");
      setMessages(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to load chat history"));
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const sendMessage = async (textToSend) => {
    const query = (textToSend ?? input).trim();
    if (!query || sending) return;
    if (!textToSend) setInput("");

    const optimisticUser = {
      id: `tmp-${Date.now()}`,
      role: "user",
      content: query,
      active_agents: [],
      agent_trace: [],
      sources: [],
    };
    setMessages((prev) => [...prev, optimisticUser]);
    setSending(true);

    try {
      const res = await api.post("/ai/chat", { message: query, session_id: "default" });
      const assistantMsg = {
        id: res.data.message_id || Date.now(),
        role: "assistant",
        content: res.data.reply,
        active_agents: res.data.active_agents || [],
        agent_trace: res.data.agent_trace || [],
        sources: res.data.sources || [],
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      toast.error(getErrorMessage(err, "AI assistant failed to respond"));
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    try {
      await api.delete("/ai/history");
      setMessages([]);
      toast.success("Conversation cleared");
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to clear history"));
    }
  };

  return (
    <Layout
      title="AI Financial Assistant"
      subtitle="LangGraph Supervisor orchestrating Expense, Budget, Savings, Advisor, and RAG agents"
      actions={
        messages.length > 0 && (
          <button
            onClick={handleClear}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium bg-slate-200 dark:bg-slate-800 hover:bg-rose-500/20 hover:text-rose-400 transition"
          >
            <Trash2 className="w-3.5 h-3.5" /> Clear History
          </button>
        )
      }
    >
      <div className="flex flex-col h-[calc(100vh-11rem)] rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm">
        {/* Agent Roster Strip */}
        <div className="px-4 py-2.5 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 flex items-center gap-2 overflow-x-auto text-xs">
          <span className="inline-flex items-center gap-1 font-semibold text-indigo-500 shrink-0">
            <Cpu className="w-3.5 h-3.5" /> LangGraph Supervisor:
          </span>
          {Object.values(AGENT_LABELS).map((label) => (
            <span
              key={label}
              className="px-2.5 py-0.5 rounded-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-300 shrink-0"
            >
              {label}
            </span>
          ))}
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-5">
          {loading ? (
            <LoadingSpinner label="Loading conversation..." />
          ) : messages.length === 0 ? (
            <div className="max-w-2xl mx-auto text-center py-10 space-y-4">
              <div className="w-12 h-12 rounded-2xl bg-indigo-500/15 text-indigo-500 flex items-center justify-center mx-auto">
                <Sparkles className="w-6 h-6" />
              </div>
              <h2 className="text-lg font-bold">Ask FinPilot Multi-Agent AI</h2>
              <p className="text-sm text-slate-500 dark:text-slate-400">
                The Supervisor Agent routes your request to one or more specialized LangGraph agents—combining your real financial records, ML predictions, and uploaded PDFs.
              </p>
              <div className="flex flex-wrap justify-center gap-2 pt-2">
                {QUICK_PROMPTS.map((q) => (
                  <button
                    key={q}
                    onClick={() => sendMessage(q)}
                    className="px-3.5 py-2 rounded-xl text-xs font-medium bg-slate-100 dark:bg-slate-800 hover:bg-indigo-600 hover:text-white transition text-left"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {msg.role === "assistant" && (
                  <div className="w-8 h-8 rounded-xl bg-indigo-600 text-white flex items-center justify-center shrink-0 mt-1">
                    <Bot className="w-4 h-4" />
                  </div>
                )}

                <div
                  className={`max-w-3xl rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    msg.role === "user"
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-100 dark:bg-slate-800/80 text-slate-900 dark:text-slate-100 border border-slate-200 dark:border-slate-700"
                  }`}
                >
                  {msg.role === "assistant" && msg.active_agents?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mb-2.5">
                      {msg.active_agents.map((a) => (
                        <span
                          key={a}
                          className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-indigo-500/15 text-indigo-400 border border-indigo-500/20"
                        >
                          {AGENT_LABELS[a] || a}
                        </span>
                      ))}
                    </div>
                  )}

                  <div className="whitespace-pre-wrap">{msg.content}</div>

                  {msg.sources?.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700 space-y-1.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
                        <FileText className="w-3 h-3" /> Referenced Documents
                      </p>
                      {msg.sources.map((src, idx) => (
                        <div
                          key={idx}
                          className="text-xs rounded-lg bg-white/60 dark:bg-slate-900/70 px-2.5 py-1.5 border border-slate-200 dark:border-slate-700"
                        >
                          <span className="font-semibold text-indigo-400">
                            {src.document_name} {src.page ? `(p.${src.page})` : ""}
                          </span>
                          <p className="text-slate-500 dark:text-slate-400 mt-0.5">{src.snippet}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {msg.role === "assistant" && msg.agent_trace?.length > 0 && (
                    <details className="mt-2.5 text-[11px] text-slate-400">
                      <summary className="cursor-pointer hover:text-indigo-400">
                        LangGraph Execution Trace ({msg.agent_trace.length} steps)
                      </summary>
                      <ul className="mt-1.5 space-y-1 pl-3 border-l border-slate-600">
                        {msg.agent_trace.map((t, i) => (
                          <li key={i}>
                            <span className="font-semibold text-slate-300">{t.agent}</span> [{t.action}]: {t.detail}
                          </li>
                        ))}
                      </ul>
                    </details>
                  )}
                </div>

                {msg.role === "user" && (
                  <div className="w-8 h-8 rounded-xl bg-slate-200 dark:bg-slate-800 flex items-center justify-center shrink-0 mt-1">
                    <User className="w-4 h-4" />
                  </div>
                )}
              </div>
            ))
          )}

          {sending && (
            <div className="flex gap-3 items-center text-xs text-slate-400">
              <div className="w-8 h-8 rounded-xl bg-indigo-600/20 text-indigo-400 flex items-center justify-center">
                <Bot className="w-4 h-4 animate-pulse" />
              </div>
              <span>Supervisor is coordinating specialized agents...</span>
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Input */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="p-3 sm:p-4 border-t border-slate-200 dark:border-slate-800 flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about your spending, budgets, savings plans, or uploaded PDFs..."
            className="flex-1 px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm focus:outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold text-sm flex items-center gap-1.5 transition"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </Layout>
  );
}
