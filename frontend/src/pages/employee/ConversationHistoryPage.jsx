import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Bot,
  MessageSquare,
  Plus,
  Search,
  Trash2,
} from "lucide-react";
import EmptyState from "../../components/EmptyState";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import { getApiErrorMessage } from "../../services/api";
import {
  createConversation,
  deleteConversation,
  listConversations,
} from "../../services/chatService";
import { formatDateTime } from "../../utils/constants";

export default function ConversationHistoryPage() {
  const navigate = useNavigate();
  const [conversations, setConversations] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState("");

  const loadConversations = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await listConversations();
      setConversations(data);
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Unable to load your conversation history.")
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return conversations;
    return conversations.filter((c) => c.title.toLowerCase().includes(q));
  }, [conversations, search]);

  const handleNewChat = async () => {
    setCreating(true);
    setError("");
    try {
      const conv = await createConversation("New Support Chat");
      navigate(`/employee/chat/${conv.id}`, {
        state: { initialMemoryContext: conv },
      });
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to create a new conversation."));
      setCreating(false);
    }
  };

  const handleDelete = async (convId) => {
    setDeletingId(convId);
    setError("");
    try {
      await deleteConversation(convId);
      setConversations((prev) => prev.filter((c) => c.id !== convId));
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to delete conversation."));
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Conversation History
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Resume previous AI troubleshooting sessions. Deleting a chat keeps
            any confirmed tickets intact.
          </p>
        </div>

        <button
          type="button"
          onClick={handleNewChat}
          disabled={creating}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold shadow-sm disabled:opacity-60"
        >
          <Plus className="h-4 w-4" />
          <span>{creating ? "Starting..." : "New AI Chat"}</span>
        </button>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadConversations} />}

      <div className="relative max-w-md">
        <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search conversations by topic..."
          className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 bg-white text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-600"
        />
      </div>

      {loading ? (
        <LoadingSpinner label="Loading conversations..." />
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={MessageSquare}
          title={
            search
              ? "No conversations match your search"
              : "No conversations yet"
          }
          description="Start a new AI support chat to troubleshoot an issue or request IT assistance."
          action={
            !search && (
              <button
                type="button"
                onClick={handleNewChat}
                className="px-4 py-2 rounded-lg bg-brand-600 text-white text-xs font-semibold hover:bg-brand-700"
              >
                Start First Conversation
              </button>
            )
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map((conv) => (
            <div
              key={conv.id}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex items-start justify-between gap-4 hover:border-brand-200 transition-colors"
            >
              <Link
                to={`/employee/chat/${conv.id}`}
                className="flex items-start gap-3.5 min-w-0 flex-1"
              >
                <div className="h-10 w-10 rounded-lg bg-brand-50 text-brand-600 flex items-center justify-center shrink-0">
                  <Bot className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <h3 className="text-sm font-semibold text-slate-900 truncate hover:text-brand-700">
                    {conv.title}
                  </h3>
                  <p className="text-xs text-slate-500 mt-1">
                    Updated {formatDateTime(conv.updated_at)}
                  </p>
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    Created {formatDateTime(conv.created_at)}
                  </p>
                </div>
              </Link>

              <button
                type="button"
                disabled={deletingId === conv.id}
                onClick={() => handleDelete(conv.id)}
                title="Delete conversation"
                className="p-2 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-colors disabled:opacity-50"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
