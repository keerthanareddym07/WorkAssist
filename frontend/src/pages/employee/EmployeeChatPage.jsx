import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  Bot,
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  HelpCircle,
  ListChecks,
  Loader2,
  MessageSquarePlus,
  Send,
  Sparkles,
  Ticket,
  User,
} from "lucide-react";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import { PriorityBadge, StatusBadge } from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";
import { getApiErrorMessage } from "../../services/api";
import {
  confirmTicketFromChat,
  createConversation,
  getConversationDetail,
  getMemoryStatus,
  listConversations,
  sendChatMessage,
} from "../../services/chatService";
import {
  formatDateTime,
  formatShortDate,
  TICKET_CATEGORIES,
  TICKET_PRIORITIES,
} from "../../utils/constants";

function parseSuggestedTicketJson(rawJson) {
  if (!rawJson) return null;
  try {
    const parsed = JSON.parse(rawJson);
    if (parsed && parsed.title && parsed.description) {
      return parsed;
    }
    return null;
  } catch {
    return null;
  }
}

export default function EmployeeChatPage() {
  const { conversationId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();

  const [conversations, setConversations] = useState([]);
  const [activeConv, setActiveConv] = useState(null);
  const [messages, setMessages] = useState([]);
  const [linkedTickets, setLinkedTickets] = useState([]);
  const [memoryStatus, setMemoryStatus] = useState(null);

  // Live structured turn metadata for the latest AI response
  const [latestTurnMeta, setLatestTurnMeta] = useState(null);
  // Genuine Hindsight memories recalled on conversation start or latest turn
  const [sessionRecalledMemories, setSessionRecalledMemories] = useState(null);
  const [showMemoryDetails, setShowMemoryDetails] = useState(false);

  // Ticket confirmation draft state
  const [ticketDraft, setTicketDraft] = useState(null);
  const [lastConfirmedTicket, setLastConfirmedTicket] = useState(null);

  const [input, setInput] = useState("");
  const [loadingList, setLoadingList] = useState(true);
  const [loadingConv, setLoadingConv] = useState(false);
  const [sending, setSending] = useState(false);
  const [confirmingTicket, setConfirmingTicket] = useState(false);
  const [error, setError] = useState("");

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending, ticketDraft, lastConfirmedTicket]);

  const loadSidebarAndStatus = useCallback(async () => {
    setLoadingList(true);
    try {
      const [convList, memStat] = await Promise.all([
        listConversations(),
        getMemoryStatus().catch(() => null),
      ]);
      setConversations(convList);
      setMemoryStatus(memStat);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load chat sessions."));
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    loadSidebarAndStatus();
  }, [loadSidebarAndStatus]);

  useEffect(() => {
    const initialMem = location.state?.initialMemoryContext;
    if (
      initialMem &&
      Number(conversationId) === initialMem.id &&
      initialMem.used_memory
    ) {
      setSessionRecalledMemories({
        summary: initialMem.memory_summary,
        memories: initialMem.recalled_memories || [],
      });
    } else if (!conversationId) {
      setSessionRecalledMemories(null);
    }
  }, [conversationId, location.state]);

  const loadConversation = useCallback(async (convId) => {
    setLoadingConv(true);
    setError("");
    setLatestTurnMeta(null);
    setLastConfirmedTicket(null);
    try {
      const detail = await getConversationDetail(convId);
      setActiveConv(detail);
      setMessages(detail.messages || []);
      setLinkedTickets(detail.linked_tickets || []);

      // Restore pending suggested ticket if the last message was an assistant recommendation and no system ticket confirmation followed it
      const msgs = detail.messages || [];
      const lastMsg = msgs[msgs.length - 1];
      if (lastMsg && lastMsg.sender === "assistant" && lastMsg.suggested_ticket_json) {
        const parsed = parseSuggestedTicketJson(lastMsg.suggested_ticket_json);
        setTicketDraft(parsed);
      } else {
        setTicketDraft(null);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load conversation."));
      setActiveConv(null);
      setMessages([]);
      setLinkedTickets([]);
      setTicketDraft(null);
    } finally {
      setLoadingConv(false);
    }
  }, []);

  useEffect(() => {
    if (conversationId) {
      loadConversation(conversationId);
    } else {
      setActiveConv(null);
      setMessages([]);
      setLinkedTickets([]);
      setLatestTurnMeta(null);
      setTicketDraft(null);
      setLastConfirmedTicket(null);
    }
  }, [conversationId, loadConversation]);

  const handleCreateNewChat = async () => {
    setError("");
    try {
      const created = await createConversation("New Support Chat");
      setConversations((prev) => [created, ...prev]);
      navigate(`/employee/chat/${created.id}`, {
        state: { initialMemoryContext: created },
      });
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to start a new chat."));
    }
  };

  const handleSend = async (e, overrideText = null) => {
    if (e) e.preventDefault();
    const content = (overrideText !== null ? overrideText : input).trim();
    if (!content || sending) return;

    setError("");
    setSending(true);
    setLastConfirmedTicket(null);
    if (overrideText === null) {
      setInput("");
    }

    try {
      let targetConvId = conversationId ? Number(conversationId) : null;
      if (!targetConvId) {
        const created = await createConversation("New Support Chat");
        targetConvId = created.id;
        setActiveConv(created);
        setConversations((prev) => [created, ...prev]);
        if (created.used_memory) {
          setSessionRecalledMemories({
            summary: created.memory_summary,
            memories: created.recalled_memories || [],
          });
        }
        navigate(`/employee/chat/${created.id}`, { replace: true });
      }

      // Optimistic user message bubble while Groq runs
      const optimisticId = `temp-${Date.now()}`;
      setMessages((prev) => [
        ...prev,
        {
          id: optimisticId,
          conversation_id: targetConvId,
          sender: "user",
          content,
          used_memory: false,
          created_at: new Date().toISOString(),
        },
      ]);

      const turn = await sendChatMessage(targetConvId, content);

      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticId),
        turn.user_message,
        turn.assistant_message,
      ]);

      setActiveConv((prev) =>
        prev
          ? { ...prev, title: turn.conversation_title }
          : { id: turn.conversation_id, title: turn.conversation_title }
      );
      setConversations((prev) =>
        prev.map((c) =>
          c.id === turn.conversation_id
            ? {
                ...c,
                title: turn.conversation_title,
                updated_at: new Date().toISOString(),
              }
            : c
        )
      );

      setLatestTurnMeta({
        messageId: turn.assistant_message.id,
        stage: turn.troubleshooting_stage,
        followUpQuestions: turn.follow_up_questions || [],
        troubleshootingSteps: turn.troubleshooting_steps || [],
        modelUsed: turn.model_used,
        usedMemory: turn.used_memory,
        memorySummary: turn.memory_summary,
        recalledMemories: turn.recalled_memories || [],
      });

      if (turn.used_memory) {
        setSessionRecalledMemories({
          summary: turn.memory_summary,
          memories: turn.recalled_memories || [],
        });
      }

      if (turn.ticket_recommended && turn.suggested_ticket) {
        setTicketDraft({ ...turn.suggested_ticket });
      } else {
        setTicketDraft(null);
      }
    } catch (err) {
      setMessages((prev) => prev.filter((m) => !String(m.id).startsWith("temp-")));
      if (overrideText === null) {
        setInput(content);
      }
      setError(
        getApiErrorMessage(
          err,
          "Unable to reach WorkAssist AI right now. Please try again."
        )
      );
    } finally {
      setSending(false);
    }
  };

  const handleConfirmTicket = async (e) => {
    e.preventDefault();
    if (!ticketDraft || !activeConv?.id || confirmingTicket) return;

    setConfirmingTicket(true);
    setError("");
    try {
      const resp = await confirmTicketFromChat(activeConv.id, {
        title: ticketDraft.title.trim(),
        description: ticketDraft.description.trim(),
        category: ticketDraft.category,
        priority: ticketDraft.priority,
      });

      setMessages((prev) => [...prev, resp.confirmation_message]);
      setLinkedTickets((prev) => [...prev, resp.ticket]);
      setLastConfirmedTicket(resp.ticket);
      setTicketDraft(null);
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Could not create support ticket. Please check fields.")
      );
    } finally {
      setConfirmingTicket(false);
    }
  };

  return (
    <div className="flex flex-col lg:flex-row gap-5 h-[calc(100vh-8.5rem)] min-h-[560px]">
      {/* Left Conversation Sidebar */}
      <aside className="lg:w-72 shrink-0 bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col overflow-hidden max-h-60 lg:max-h-full">
        <div className="p-4 border-b border-slate-200 flex items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold text-slate-900">Support Chats</h2>
            <p className="text-[11px] text-slate-500">
              {conversations.length} session{conversations.length === 1 ? "" : "s"}
            </p>
          </div>
          <button
            type="button"
            onClick={handleCreateNewChat}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold transition-colors"
          >
            <MessageSquarePlus className="h-3.5 w-3.5" />
            New
          </button>
        </div>

        <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
          {loadingList ? (
            <LoadingSpinner size="sm" label="Loading..." />
          ) : conversations.length === 0 ? (
            <p className="p-4 text-xs text-slate-500 text-center">
              No previous chats yet. Start typing below to begin!
            </p>
          ) : (
            conversations.map((conv) => {
              const isSelected = Number(conversationId) === conv.id;
              return (
                <button
                  key={conv.id}
                  type="button"
                  onClick={() => navigate(`/employee/chat/${conv.id}`)}
                  className={`w-full text-left px-4 py-3 transition-colors ${
                    isSelected
                      ? "bg-brand-50 border-l-4 border-l-brand-600"
                      : "hover:bg-slate-50"
                  }`}
                >
                  <p
                    className={`text-xs font-semibold truncate ${
                      isSelected ? "text-brand-800" : "text-slate-800"
                    }`}
                  >
                    {conv.title}
                  </p>
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    {formatShortDate(conv.updated_at)}
                  </p>
                </button>
              );
            })
          )}
        </div>
      </aside>

      {/* Main Chat Panel */}
      <section className="flex-1 bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col overflow-hidden min-w-0">
        {/* Chat Header */}
        <div className="px-5 py-3.5 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3 bg-white">
          <div className="flex items-center gap-3 min-w-0">
            <div className="h-9 w-9 rounded-xl bg-brand-900 text-white flex items-center justify-center shrink-0">
              <Bot className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h1 className="text-sm sm:text-base font-bold text-slate-900 truncate">
                {activeConv?.title || "WorkAssist AI Troubleshooting"}
              </h1>
              <p className="text-xs text-slate-500">
                {latestTurnMeta?.modelUsed
                  ? `Model: ${latestTurnMeta.modelUsed}`
                  : "Guided IT diagnostics & confirmation-gated ticketing"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            {memoryStatus && (
              <span
                title={`Bank: ${memoryStatus.bank_id}`}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium border ${
                  memoryStatus.reachable
                    ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                    : "bg-slate-100 text-slate-600 border-slate-200"
                }`}
              >
                <BrainCircuit className="h-3.5 w-3.5" />
                {memoryStatus.reachable
                  ? "Hindsight Connected"
                  : "Hindsight Offline"}
              </span>
            )}
          </div>
        </div>

        {/* Genuine Hindsight Recalled Memory Banner (ONLY shown when used_memory is genuinely true) */}
        {sessionRecalledMemories && (
          <div className="bg-indigo-50 border-b border-indigo-200 px-5 py-2.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-indigo-900">
                <BrainCircuit className="h-4 w-4 text-indigo-600 shrink-0" />
                <span>
                  {sessionRecalledMemories.summary ||
                    "Hindsight persistent memory recalled context from your prior sessions."}
                </span>
              </div>
              {sessionRecalledMemories.memories?.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowMemoryDetails((prev) => !prev)}
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-700 hover:text-indigo-900 shrink-0"
                >
                  {showMemoryDetails ? (
                    <>
                      Hide <ChevronUp className="h-3.5 w-3.5" />
                    </>
                  ) : (
                    <>
                      Details ({sessionRecalledMemories.memories.length}){" "}
                      <ChevronDown className="h-3.5 w-3.5" />
                    </>
                  )}
                </button>
              )}
            </div>
            {showMemoryDetails &&
              sessionRecalledMemories.memories?.length > 0 && (
                <ul className="mt-2 space-y-1 text-xs text-indigo-800 list-disc list-inside">
                  {sessionRecalledMemories.memories.map((mem, idx) => (
                    <li key={idx}>{mem}</li>
                  ))}
                </ul>
              )}
          </div>
        )}

        {/* Linked Saved Tickets Strip */}
        {linkedTickets.length > 0 && (
          <div className="bg-emerald-50/70 border-b border-emerald-200 px-5 py-2 flex items-center gap-2 flex-wrap">
            <span className="text-xs font-semibold text-emerald-900 flex items-center gap-1.5">
              <Ticket className="h-3.5 w-3.5 text-emerald-700" />
              Linked Support Ticket{linkedTickets.length > 1 ? "s" : ""}:
            </span>
            {linkedTickets.map((t) => (
              <Link
                key={t.id}
                to={`/employee/tickets/${t.id}`}
                className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-white border border-emerald-300 text-xs font-mono font-semibold text-emerald-800 hover:bg-emerald-100"
              >
                <span>{t.ticket_code}</span>
                <span className="font-sans font-normal text-slate-600">
                  ({t.status})
                </span>
              </Link>
            ))}
          </div>
        )}

        {/* Messages Feed */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4 bg-slate-50/60">
          {error && <ErrorBanner message={error} />}

          {loadingConv ? (
            <LoadingSpinner label="Loading conversation messages..." />
          ) : messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-lg mx-auto py-8">
              <div className="h-14 w-14 rounded-2xl bg-brand-50 text-brand-600 flex items-center justify-center mb-4">
                <Sparkles className="h-7 w-7" />
              </div>
              <h2 className="text-lg font-bold text-slate-900">
                How can WorkAssist help you today, {user?.full_name?.split(" ")[0]}?
              </h2>
              <p className="text-sm text-slate-500 mt-1.5 leading-relaxed">
                Describe any Wi-Fi, VPN, software, email, hardware, or access
                issue. I will ask clarifying questions, guide you through
                troubleshooting steps, and create a support ticket only after
                your confirmation.
              </p>
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                {[
                  "My corporate VPN disconnects every 10 minutes on Wi-Fi.",
                  "Outlook keeps asking for my password after a reset.",
                  "I need GitHub Enterprise SSO access for my team repo.",
                ].map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => handleSend(null, sample)}
                    className="text-xs px-3 py-2 rounded-xl border border-slate-200 bg-white hover:border-brand-300 hover:bg-brand-50/50 text-slate-700 transition-colors"
                  >
                    “{sample}”
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              if (msg.sender === "system") {
                return (
                  <div
                    key={msg.id}
                    className="flex justify-center"
                  >
                    <div className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-900 shadow-xs">
                      <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                      <span>{msg.content}</span>
                    </div>
                  </div>
                );
              }

              const isUser = msg.sender === "user";
              const isLatestAssistant =
                !isUser && latestTurnMeta?.messageId === msg.id;

              return (
                <div
                  key={msg.id}
                  className={`flex items-start gap-3 ${
                    isUser ? "justify-end" : "justify-start"
                  }`}
                >
                  {!isUser && (
                    <div className="h-8 w-8 rounded-lg bg-brand-900 text-white flex items-center justify-center shrink-0 mt-0.5">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}

                  <div
                    className={`max-w-[85%] sm:max-w-[75%] space-y-2.5 ${
                      isUser ? "items-end" : "items-start"
                    }`}
                  >
                    <div
                      className={`rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap shadow-xs ${
                        isUser
                          ? "bg-brand-600 text-white rounded-tr-sm"
                          : "bg-white border border-slate-200 text-slate-800 rounded-tl-sm"
                      }`}
                    >
                      {!isUser && msg.used_memory && (
                        <div className="mb-2 rounded-lg bg-indigo-50 border border-indigo-200 px-2.5 py-1.5 text-[11px] text-indigo-800">
                          <div className="inline-flex items-center gap-1.5 font-semibold text-indigo-700">
                            <BrainCircuit className="h-3 w-3 shrink-0" />
                            <span>Hindsight Memory Recalled</span>
                          </div>
                          {msg.memory_summary && (
                            <p className="mt-0.5 text-indigo-700/90 leading-snug">
                              {msg.memory_summary}
                            </p>
                          )}
                        </div>
                      )}
                      <div>{msg.content}</div>
                      <p
                        className={`text-[10px] mt-1.5 ${
                          isUser ? "text-indigo-100" : "text-slate-400"
                        }`}
                      >
                        {formatDateTime(msg.created_at)}
                      </p>
                    </div>

                    {/* Troubleshooting Steps Card */}
                    {isLatestAssistant &&
                      latestTurnMeta.troubleshootingSteps.length > 0 && (
                        <div className="bg-white rounded-xl border border-slate-200 p-3.5 shadow-xs">
                          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-900 mb-2">
                            <ListChecks className="h-4 w-4 text-brand-600" />
                            <span>Recommended Troubleshooting Steps</span>
                          </div>
                          <ol className="space-y-1.5 text-xs text-slate-700 list-decimal list-inside">
                            {latestTurnMeta.troubleshootingSteps.map(
                              (step, idx) => (
                                <li key={idx} className="leading-relaxed">
                                  {step}
                                </li>
                              )
                            )}
                          </ol>
                        </div>
                      )}

                    {/* Follow-up Questions Chips */}
                    {isLatestAssistant &&
                      latestTurnMeta.followUpQuestions.length > 0 && (
                        <div className="bg-slate-100/80 rounded-xl border border-slate-200 p-3">
                          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-2">
                            <HelpCircle className="h-3.5 w-3.5 text-brand-600" />
                            <span>Follow-up Questions (click to answer)</span>
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {latestTurnMeta.followUpQuestions.map((q, idx) => (
                              <button
                                key={idx}
                                type="button"
                                onClick={() => setInput(`${q} `)}
                                className="text-left text-xs px-2.5 py-1.5 rounded-lg bg-white border border-slate-200 hover:border-brand-400 hover:text-brand-700 text-slate-700 transition-colors"
                              >
                                {q}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                  </div>

                  {isUser && (
                    <div className="h-8 w-8 rounded-lg bg-slate-200 text-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                      <User className="h-4 w-4" />
                    </div>
                  )}
                </div>
              );
            })
          )}

          {/* AI Loading Bubble */}
          {sending && (
            <div className="flex items-start gap-3">
              <div className="h-8 w-8 rounded-lg bg-brand-900 text-white flex items-center justify-center shrink-0">
                <Bot className="h-4 w-4" />
              </div>
              <div className="bg-white border border-slate-200 rounded-2xl rounded-tl-sm px-4 py-3 text-sm text-slate-500 flex items-center gap-2.5">
                <Loader2 className="h-4 w-4 animate-spin text-brand-600" />
                <span>WorkAssist AI is analyzing your issue...</span>
              </div>
            </div>
          )}

          {/* Confirmation-Gated Suggested Ticket Form */}
          {ticketDraft && (
            <form
              onSubmit={handleConfirmTicket}
              className="bg-white rounded-2xl border-2 border-brand-200 shadow-sm p-5 space-y-4"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-2.5">
                  <div className="h-9 w-9 rounded-lg bg-brand-50 text-brand-600 flex items-center justify-center shrink-0">
                    <AlertTriangle className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">
                      Ticket Recommendation — Confirmation Required
                    </h3>
                    <p className="text-xs text-slate-500">
                      No ticket has been created yet. Review or edit the details
                      below and click Confirm to save it.
                    </p>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Ticket Title
                  </label>
                  <input
                    type="text"
                    required
                    minLength={3}
                    maxLength={200}
                    value={ticketDraft.title}
                    onChange={(e) =>
                      setTicketDraft((prev) => ({
                        ...prev,
                        title: e.target.value,
                      }))
                    }
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Category
                  </label>
                  <select
                    value={ticketDraft.category}
                    onChange={(e) =>
                      setTicketDraft((prev) => ({
                        ...prev,
                        category: e.target.value,
                      }))
                    }
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-600"
                  >
                    {TICKET_CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Priority
                  </label>
                  <select
                    value={ticketDraft.priority}
                    onChange={(e) =>
                      setTicketDraft((prev) => ({
                        ...prev,
                        priority: e.target.value,
                      }))
                    }
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-600"
                  >
                    {TICKET_PRIORITIES.map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Description
                  </label>
                  <textarea
                    required
                    minLength={5}
                    rows={3}
                    value={ticketDraft.description}
                    onChange={(e) =>
                      setTicketDraft((prev) => ({
                        ...prev,
                        description: e.target.value,
                      }))
                    }
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-600"
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-end gap-2.5 pt-1">
                <button
                  type="button"
                  onClick={() => setTicketDraft(null)}
                  className="px-3.5 py-2 rounded-lg border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Keep Troubleshooting
                </button>
                <button
                  type="submit"
                  disabled={confirmingTicket}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold shadow-sm disabled:opacity-60"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  <span>
                    {confirmingTicket
                      ? "Creating Ticket..."
                      : "Confirm & Create Ticket"}
                  </span>
                </button>
              </div>
            </form>
          )}

          {/* Newly Confirmed Ticket Receipt Card */}
          {lastConfirmedTicket && (
            <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-mono text-xs font-bold text-emerald-800 bg-white border border-emerald-300 px-2.5 py-0.5 rounded">
                    {lastConfirmedTicket.ticket_code}
                  </span>
                  <PriorityBadge priority={lastConfirmedTicket.priority} />
                  <StatusBadge status={lastConfirmedTicket.status} />
                </div>
                <p className="text-sm font-semibold text-emerald-950 mt-1.5">
                  {lastConfirmedTicket.title}
                </p>
                <p className="text-xs text-emerald-800 mt-0.5">
                  Your support ticket has been saved to the helpdesk queue.
                </p>
              </div>
              <Link
                to={`/employee/tickets/${lastConfirmedTicket.id}`}
                className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold shrink-0"
              >
                View Ticket {lastConfirmedTicket.ticket_code}
              </Link>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Message Composer */}
        <form
          onSubmit={(e) => handleSend(e)}
          className="p-3 sm:p-4 border-t border-slate-200 bg-white flex items-end gap-2.5"
        >
          <textarea
            rows={2}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSend(e);
              }
            }}
            placeholder="Describe your IT or workplace issue... (Enter to send, Shift+Enter for new line)"
            className="flex-1 resize-none px-4 py-2.5 rounded-xl border border-slate-300 text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-600 max-h-32 leading-snug"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold shadow-sm transition-colors shrink-0"
          >
            <Send className="h-4 w-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </section>
    </div>
  );
}
