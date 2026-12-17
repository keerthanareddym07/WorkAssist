import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bot, Filter, Search, Ticket, X } from "lucide-react";
import EmptyState from "../../components/EmptyState";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/StatusBadge";
import { getApiErrorMessage } from "../../services/api";
import { getEmployeeTickets } from "../../services/ticketService";
import {
  formatShortDate,
  TICKET_CATEGORIES,
  TICKET_PRIORITIES,
  TICKET_STATUSES,
} from "../../utils/constants";

export default function TicketHistoryPage() {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");

  const loadTickets = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getEmployeeTickets({
        search,
        category,
        status,
        priority,
      });
      setTickets(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load your ticket history."));
    } finally {
      setLoading(false);
    }
  }, [search, category, status, priority]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadTickets();
    }, 200);
    return () => clearTimeout(timer);
  }, [loadTickets]);

  const hasFilters = Boolean(search || category || status || priority);

  const clearFilters = () => {
    setSearch("");
    setCategory("");
    setStatus("");
    setPriority("");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Support Tickets</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Track status, priority, and IT agent assignments for your confirmed
            requests.
          </p>
        </div>

        <Link
          to="/employee/chat"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold shadow-sm"
        >
          <Bot className="h-4 w-4" />
          <span>Report Issue via AI Chat</span>
        </Link>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadTickets} />}

      {/* Search & Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="lg:col-span-2 relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by ticket ID (e.g. WA-1001) or keyword..."
              className="w-full pl-10 pr-3.5 py-2 rounded-lg border border-slate-200 text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-600"
            />
          </div>

          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            aria-label="Filter by status"
            className="px-3 py-2 rounded-lg border border-slate-200 bg-white text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-600"
          >
            <option value="">All Statuses</option>
            {TICKET_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>

          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
            aria-label="Filter by priority"
            className="px-3 py-2 rounded-lg border border-slate-200 bg-white text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-600"
          >
            <option value="">All Priorities</option>
            {TICKET_PRIORITIES.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            aria-label="Filter by category"
            className="px-3 py-2 rounded-lg border border-slate-200 bg-white text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-600"
          >
            <option value="">All Categories</option>
            {TICKET_CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        {hasFilters && (
          <div className="flex items-center justify-between text-xs text-slate-500 pt-1">
            <span className="inline-flex items-center gap-1.5">
              <Filter className="h-3.5 w-3.5" />
              Showing {tickets.length} matching ticket
              {tickets.length === 1 ? "" : "s"}
            </span>
            <button
              type="button"
              onClick={clearFilters}
              className="inline-flex items-center gap-1 font-semibold text-brand-600 hover:text-brand-700"
            >
              <X className="h-3.5 w-3.5" />
              Clear filters
            </button>
          </div>
        )}
      </div>

      {loading ? (
        <LoadingSpinner label="Loading your tickets..." />
      ) : tickets.length === 0 ? (
        <EmptyState
          icon={Ticket}
          title={
            hasFilters
              ? "No tickets match the selected filters"
              : "No tickets created yet"
          }
          description={
            hasFilters
              ? "Try broadening your search or clearing active filters."
              : "Use the AI Support Chat to troubleshoot an issue and confirm ticket creation when needed."
          }
          action={
            hasFilters ? (
              <button
                type="button"
                onClick={clearFilters}
                className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Clear Filters
              </button>
            ) : (
              <Link
                to="/employee/chat"
                className="px-4 py-2 rounded-lg bg-brand-600 text-white text-xs font-semibold hover:bg-brand-700"
              >
                Open AI Chat
              </Link>
            )
          }
        />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <th className="py-3.5 px-4">Ticket ID</th>
                  <th className="py-3.5 px-4">Subject</th>
                  <th className="py-3.5 px-4">Category</th>
                  <th className="py-3.5 px-4">Priority</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Assigned Agent</th>
                  <th className="py-3.5 px-4">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {tickets.map((ticket) => (
                  <tr
                    key={ticket.id}
                    className="hover:bg-slate-50 transition-colors"
                  >
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <Link
                        to={`/employee/tickets/${ticket.id}`}
                        className="font-mono text-xs font-semibold text-brand-700 bg-brand-50 px-2.5 py-1 rounded hover:bg-brand-100"
                      >
                        {ticket.ticket_code}
                      </Link>
                    </td>
                    <td className="py-3.5 px-4 min-w-[220px] max-w-md">
                      <Link
                        to={`/employee/tickets/${ticket.id}`}
                        className="font-semibold text-slate-900 hover:text-brand-700 line-clamp-2"
                      >
                        {ticket.title}
                      </Link>
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <CategoryBadge category={ticket.category} />
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <PriorityBadge priority={ticket.priority} />
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <StatusBadge status={ticket.status} />
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap text-slate-600 text-xs">
                      {ticket.assigned_admin_name || "Unassigned"}
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap text-slate-500 text-xs">
                      {formatShortDate(ticket.updated_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
