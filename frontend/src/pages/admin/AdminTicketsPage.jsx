import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Filter, Search, TicketCheck, X } from "lucide-react";
import EmptyState from "../../components/EmptyState";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/StatusBadge";
import { getApiErrorMessage } from "../../services/api";
import { getTickets } from "../../services/ticketService";
import {
  formatShortDate,
  TICKET_CATEGORIES,
  TICKET_PRIORITIES,
  TICKET_STATUSES,
} from "../../utils/constants";

export default function AdminTicketsPage() {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [category, setCategory] = useState("");

  const loadTickets = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getTickets({ search, status, priority, category });
      setTickets(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load support ticket queue."));
    } finally {
      setLoading(false);
    }
  }, [search, status, priority, category]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadTickets();
    }, 200);
    return () => clearTimeout(timer);
  }, [loadTickets]);

  const hasFilters = Boolean(search || status || priority || category);

  const clearFilters = () => {
    setSearch("");
    setStatus("");
    setPriority("");
    setCategory("");
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          All Support Tickets
        </h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Search, filter, assign agents, update status, and manage internal
          notes.
        </p>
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
              placeholder="Search ticket code, title, or description..."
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

        <div className="flex items-center justify-between text-xs text-slate-500">
          <span className="inline-flex items-center gap-1.5">
            <Filter className="h-3.5 w-3.5" />
            {tickets.length} ticket{tickets.length === 1 ? "" : "s"} found
          </span>
          {hasFilters && (
            <button
              type="button"
              onClick={clearFilters}
              className="inline-flex items-center gap-1 font-semibold text-brand-600 hover:text-brand-700"
            >
              <X className="h-3.5 w-3.5" />
              Reset filters
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading ticket queue..." />
      ) : tickets.length === 0 ? (
        <EmptyState
          icon={TicketCheck}
          title="No matching tickets"
          description="Try clearing or adjusting your search filters."
          action={
            hasFilters && (
              <button
                type="button"
                onClick={clearFilters}
                className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Clear Filters
              </button>
            )
          }
        />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <th className="py-3.5 px-3">Ticket ID</th>
                  <th className="py-3.5 px-3">Subject</th>
                  <th className="py-3.5 px-3">Employee</th>
                  <th className="py-3.5 px-3">Category</th>
                  <th className="py-3.5 px-3">Priority</th>
                  <th className="py-3.5 px-3">Status</th>
                  <th className="py-3.5 px-3">Assigned Agent</th>
                  <th className="py-3.5 px-3">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {tickets.map((ticket) => (
                  <tr
                    key={ticket.id}
                    className="hover:bg-slate-50 transition-colors"
                  >
                    <td className="py-3.5 px-3 whitespace-nowrap">
                      <Link
                        to={`/admin/tickets/${ticket.id}`}
                        className="font-mono text-xs font-semibold text-brand-700 bg-brand-50 px-2.5 py-1 rounded hover:bg-brand-100"
                      >
                        {ticket.ticket_code}
                      </Link>
                    </td>
                    <td className="py-3.5 px-3 min-w-[220px] max-w-md">
                      <Link
                        to={`/admin/tickets/${ticket.id}`}
                        className="font-semibold text-slate-900 hover:text-brand-700 line-clamp-2"
                      >
                        {ticket.title}
                      </Link>
                    </td>
                    <td className="py-3.5 px-3 whitespace-nowrap">
                      <div className="text-xs">
                        <p className="font-medium text-slate-900">
                          {ticket.employee_name || "Employee"}
                        </p>
                        <p className="text-slate-400">
                          {ticket.employee_department || "General"}
                        </p>
                      </div>
                    </td>
                    <td className="py-3.5 px-3 whitespace-nowrap">
                      <CategoryBadge category={ticket.category} />
                    </td>
                    <td className="py-3.5 px-3 whitespace-nowrap">
                      <PriorityBadge priority={ticket.priority} />
                    </td>
                    <td className="py-3.5 px-3 whitespace-nowrap">
                      <StatusBadge status={ticket.status} />
                    </td>
                    <td className="py-3.5 px-3 whitespace-nowrap text-xs">
                      {ticket.assigned_admin_name ? (
                        <span className="font-medium text-slate-800">
                          {ticket.assigned_admin_name}
                        </span>
                      ) : (
                        <span className="text-amber-600 font-medium">
                          Unassigned
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 px-3 whitespace-nowrap text-xs text-slate-500">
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
