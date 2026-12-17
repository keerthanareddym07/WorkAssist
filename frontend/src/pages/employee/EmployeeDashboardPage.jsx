import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  BrainCircuit,
  CheckCircle2,
  Clock,
  FolderOpen,
  Laptop,
  Lock,
  Mail,
  Ticket,
  Wifi,
} from "lucide-react";
import EmptyState from "../../components/EmptyState";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import StatCard from "../../components/StatCard";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";
import { getApiErrorMessage } from "../../services/api";
import { createConversation, getMemoryStatus } from "../../services/chatService";
import { getEmployeeDashboard } from "../../services/ticketService";
import { formatShortDate } from "../../utils/constants";

const QUICK_TOPICS = [
  {
    title: "VPN & Wi-Fi Connectivity",
    promptTitle: "VPN or Wi-Fi Connectivity Issue",
    icon: Wifi,
  },
  {
    title: "Email & Outlook Access",
    promptTitle: "Email or Outlook Issue",
    icon: Mail,
  },
  {
    title: "Software & App Crash",
    promptTitle: "Application Crash Support",
    icon: Laptop,
  },
  {
    title: "Account & SSO Permissions",
    promptTitle: "Account or SSO Access Request",
    icon: Lock,
  },
];

export default function EmployeeDashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [dashboard, setDashboard] = useState(null);
  const [memoryStatus, setMemoryStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [startingTopic, setStartingTopic] = useState("");
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [dashData, memData] = await Promise.all([
        getEmployeeDashboard(),
        getMemoryStatus().catch(() => null),
      ]);
      setDashboard(dashData);
      setMemoryStatus(memData);
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Unable to load your dashboard right now.")
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleQuickStartChat = async (topicTitle = "New Support Chat") => {
    setStartingTopic(topicTitle);
    try {
      const conv = await createConversation(topicTitle);
      navigate(`/employee/chat/${conv.id}`, {
        state: { initialMemoryContext: conv },
      });
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Unable to start a new AI support chat.")
      );
      setStartingTopic("");
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading your helpdesk dashboard..." />;
  }

  return (
    <div className="space-y-6">
      {error && <ErrorBanner message={error} onRetry={loadDashboard} />}

      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-brand-900 to-brand-700 rounded-2xl p-6 sm:p-7 text-white shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-5">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-indigo-200">
            {user?.department || "Enterprise Employee"} Portal
          </p>
          <h1 className="text-2xl sm:text-3xl font-bold mt-1">
            Welcome back, {dashboard?.employee_name || user?.full_name}
          </h1>
          <p className="text-sm text-indigo-100 mt-1.5 max-w-2xl">
            Get guided AI troubleshooting for IT or workplace issues, or track
            your active support requests in real time.
          </p>
        </div>

        <button
          type="button"
          disabled={Boolean(startingTopic)}
          onClick={() => handleQuickStartChat("New Support Chat")}
          className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-white text-brand-900 hover:bg-indigo-50 font-semibold text-sm shadow-sm shrink-0 transition-colors disabled:opacity-60"
        >
          <Bot className="h-4 w-4 text-brand-600" />
          <span>
            {startingTopic ? "Starting Chat..." : "Start AI Troubleshooting"}
          </span>
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>

      {/* KPI Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Tickets"
          value={dashboard?.total_tickets ?? 0}
          subtitle="All submitted requests"
          icon={Ticket}
          accentClass="bg-brand-50 text-brand-600"
        />
        <StatCard
          title="Open Tickets"
          value={dashboard?.open_tickets ?? 0}
          subtitle="Open & in progress"
          icon={FolderOpen}
          accentClass="bg-blue-50 text-blue-600"
        />
        <StatCard
          title="Pending Tickets"
          value={dashboard?.pending_tickets ?? 0}
          subtitle="Awaiting updates"
          icon={Clock}
          accentClass="bg-amber-50 text-amber-600"
        />
        <StatCard
          title="Resolved Tickets"
          value={dashboard?.resolved_tickets ?? 0}
          subtitle="Resolved & closed"
          icon={CheckCircle2}
          accentClass="bg-emerald-50 text-emerald-600"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Support Requests */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Recent Support Requests
              </h2>
              <p className="text-xs text-slate-500">
                Your latest helpdesk tickets from SQLite
              </p>
            </div>
            <Link
              to="/employee/tickets"
              className="text-xs font-semibold text-brand-600 hover:text-brand-700 inline-flex items-center gap-1"
            >
              View all <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {!dashboard?.recent_tickets?.length ? (
            <div className="p-6">
              <EmptyState
                icon={Ticket}
                title="No support tickets yet"
                description="Start an AI support chat when you run into a technical issue. Tickets are created only after you confirm."
                action={
                  <button
                    type="button"
                    onClick={() => handleQuickStartChat("New Support Chat")}
                    className="px-4 py-2 rounded-lg bg-brand-600 text-white text-xs font-semibold hover:bg-brand-700"
                  >
                    Open AI Support Chat
                  </button>
                }
              />
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {dashboard.recent_tickets.map((ticket) => (
                <Link
                  key={ticket.id}
                  to={`/employee/tickets/${ticket.id}`}
                  className="block px-5 py-4 hover:bg-slate-50 transition-colors"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-xs font-mono font-semibold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
                          {ticket.ticket_code}
                        </span>
                        <CategoryBadge category={ticket.category} />
                        <span className="text-xs text-slate-400">
                          {formatShortDate(ticket.created_at)}
                        </span>
                      </div>
                      <p className="text-sm font-semibold text-slate-900 mt-1.5 truncate">
                        {ticket.title}
                      </p>
                      <p className="text-xs text-slate-500 mt-0.5">
                        Assigned to:{" "}
                        <span className="font-medium text-slate-700">
                          {ticket.assigned_admin_name || "Unassigned"}
                        </span>
                      </p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <PriorityBadge priority={ticket.priority} />
                      <StatusBadge status={ticket.status} />
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>

        {/* Right Column: Quick Topics + Memory Status */}
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
            <h2 className="text-base font-semibold text-slate-900">
              Quick AI Support Topics
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Launch a pre-titled troubleshooting session
            </p>
            <div className="mt-4 space-y-2.5">
              {QUICK_TOPICS.map(({ title, promptTitle, icon: Icon }) => (
                <button
                  key={title}
                  type="button"
                  disabled={Boolean(startingTopic)}
                  onClick={() => handleQuickStartChat(promptTitle)}
                  className="w-full flex items-center justify-between gap-3 px-3.5 py-3 rounded-xl border border-slate-200 hover:border-brand-300 hover:bg-brand-50/40 text-left transition-colors disabled:opacity-60"
                >
                  <div className="flex items-center gap-3">
                    <div className="h-8 w-8 rounded-lg bg-slate-100 text-brand-600 flex items-center justify-center shrink-0">
                      <Icon className="h-4 w-4" />
                    </div>
                    <span className="text-sm font-medium text-slate-800">
                      {title}
                    </span>
                  </div>
                  <ArrowRight className="h-4 w-4 text-slate-400" />
                </button>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <BrainCircuit className="h-4 w-4 text-brand-600" />
                <h2 className="text-sm font-semibold text-slate-900">
                  Hindsight Persistent Memory
                </h2>
              </div>
              {memoryStatus?.reachable ? (
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                  Connected
                </span>
              ) : (
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-amber-50 text-amber-700 border border-amber-200">
                  Offline
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-2 leading-relaxed">
              {memoryStatus?.reachable
                ? `Your isolated memory bank (${memoryStatus.bank_id}) is active and ready to recall prior support context across chats.`
                : `Hindsight service (${memoryStatus?.base_url || "http://localhost:8888"}) is currently unreachable. Standard Groq AI troubleshooting remains fully operational.`}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
