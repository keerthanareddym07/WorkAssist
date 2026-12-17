import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Building2,
  Calendar,
  CheckCircle2,
  Eye,
  Lock,
  Mail,
  MessageSquarePlus,
  Save,
  User,
} from "lucide-react";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/StatusBadge";
import { listSupportAgents } from "../../services/adminService";
import { getApiErrorMessage } from "../../services/api";
import {
  addTicketNote,
  getTicketById,
  updateTicket,
} from "../../services/ticketService";
import {
  formatDateTime,
  TICKET_PRIORITIES,
  TICKET_STATUSES,
} from "../../utils/constants";

export default function AdminTicketDetailPage() {
  const { ticketId } = useParams();

  const [ticket, setTicket] = useState(null);
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  // Editable management fields
  const [statusVal, setStatusVal] = useState("Open");
  const [priorityVal, setPriorityVal] = useState("Medium");
  const [assignedAdminId, setAssignedAdminId] = useState("");
  const [savingMeta, setSavingMeta] = useState(false);

  // Note creation state
  const [noteText, setNoteText] = useState("");
  const [isInternal, setIsInternal] = useState(true);
  const [savingNote, setSavingNote] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [ticketData, agentsData] = await Promise.all([
        getTicketById(ticketId),
        listSupportAgents(),
      ]);
      setTicket(ticketData);
      setAgents(agentsData);
      setStatusVal(ticketData.status);
      setPriorityVal(ticketData.priority);
      setAssignedAdminId(
        ticketData.assigned_admin_id ? String(ticketData.assigned_admin_id) : ""
      );
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load ticket details."));
    } finally {
      setLoading(false);
    }
  }, [ticketId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSaveChanges = async (e) => {
    e.preventDefault();
    setSavingMeta(true);
    setError("");
    setSuccessMsg("");
    try {
      const updated = await updateTicket(ticketId, {
        status: statusVal,
        priority: priorityVal,
        assigned_admin_id: assignedAdminId ? Number(assignedAdminId) : null,
      });
      setTicket(updated);
      setSuccessMsg("Ticket assignment, status, and priority updated.");
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to update ticket."));
    } finally {
      setSavingMeta(false);
    }
  };

  const handleAddNote = async (e) => {
    e.preventDefault();
    const trimmed = noteText.trim();
    if (trimmed.length < 2) {
      setError("Note must be at least 2 characters.");
      return;
    }

    setSavingNote(true);
    setError("");
    setSuccessMsg("");
    try {
      const createdNote = await addTicketNote(ticketId, {
        note: trimmed,
        is_internal: isInternal,
      });
      setTicket((prev) =>
        prev
          ? {
              ...prev,
              notes: [...(prev.notes || []), createdNote],
            }
          : prev
      );
      setNoteText("");
      setSuccessMsg(
        isInternal
          ? "Internal support note saved (hidden from employee)."
          : "Public support note posted to ticket."
      );
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to add note."));
    } finally {
      setSavingNote(false);
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading ticket management view..." />;
  }

  if (!ticket && error) {
    return (
      <div className="space-y-4">
        <Link
          to="/admin/tickets"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Ticket Queue
        </Link>
        <ErrorBanner message={error} onRetry={loadData} />
      </div>
    );
  }

  if (!ticket) return null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <Link
          to="/admin/tickets"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Ticket Queue
        </Link>
      </div>

      {error && <ErrorBanner message={error} />}

      {successMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Columns: Ticket Detail & Support Notes */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-mono text-xs font-bold text-brand-700 bg-brand-50 px-2.5 py-1 rounded">
                    {ticket.ticket_code}
                  </span>
                  <CategoryBadge category={ticket.category} />
                </div>
                <h1 className="text-xl font-bold text-slate-900 mt-2.5">
                  {ticket.title}
                </h1>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <PriorityBadge priority={ticket.priority} />
                <StatusBadge status={ticket.status} />
              </div>
            </div>

            <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Reported Description
              </p>
              <p className="text-sm text-slate-800 whitespace-pre-wrap leading-relaxed">
                {ticket.description}
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2 border-t border-slate-100 text-xs">
              <div className="flex items-start gap-2 text-slate-600">
                <User className="h-4 w-4 text-slate-400 shrink-0 mt-0.5" />
                <div>
                  <p className="text-slate-400">Requester</p>
                  <p className="font-semibold text-slate-900">
                    {ticket.employee_name || "Employee"}
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-2 text-slate-600">
                <Mail className="h-4 w-4 text-slate-400 shrink-0 mt-0.5" />
                <div>
                  <p className="text-slate-400">Email</p>
                  <p className="font-medium text-slate-800 truncate">
                    {ticket.employee_email || "—"}
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-2 text-slate-600">
                <Building2 className="h-4 w-4 text-slate-400 shrink-0 mt-0.5" />
                <div>
                  <p className="text-slate-400">Department</p>
                  <p className="font-semibold text-slate-900">
                    {ticket.employee_department || "General"}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Support Notes Section */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-5">
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Support Notes & Internal Investigation Log
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Internal notes are visible only to administrators and support
                agents.
              </p>
            </div>

            {!ticket.notes?.length ? (
              <p className="text-sm text-slate-500 bg-slate-50 border border-slate-200 rounded-xl p-4">
                No support notes added yet.
              </p>
            ) : (
              <div className="space-y-3">
                {ticket.notes.map((note) => (
                  <div
                    key={note.id}
                    className={`rounded-xl border p-4 ${
                      note.is_internal
                        ? "bg-amber-50/70 border-amber-200"
                        : "bg-slate-50 border-slate-200"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 flex-wrap mb-1.5">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold text-slate-900">
                          {note.author_name || "Admin"}
                        </span>
                        {note.is_internal ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium bg-amber-100 text-amber-800 border border-amber-300">
                            <Lock className="h-3 w-3" />
                            Internal Only
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium bg-blue-100 text-blue-800 border border-blue-200">
                            <Eye className="h-3 w-3" />
                            Employee Visible
                          </span>
                        )}
                      </div>
                      <span className="text-xs text-slate-500">
                        {formatDateTime(note.created_at)}
                      </span>
                    </div>
                    <p className="text-sm text-slate-800 whitespace-pre-wrap">
                      {note.note}
                    </p>
                  </div>
                ))}
              </div>
            )}

            <form
              onSubmit={handleAddNote}
              className="pt-4 border-t border-slate-200 space-y-3"
            >
              <label
                htmlFor="admin-note-input"
                className="block text-xs font-semibold text-slate-700"
              >
                Add Support Note
              </label>
              <textarea
                id="admin-note-input"
                rows={3}
                required
                minLength={2}
                value={noteText}
                onChange={(e) => setNoteText(e.target.value)}
                placeholder="Document diagnostics, escalation details, or resolution steps..."
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-600"
              />

              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={isInternal}
                    onChange={(e) => setIsInternal(e.target.checked)}
                    className="rounded border-slate-300 text-brand-600 focus:ring-brand-600"
                  />
                  <span>
                    Internal note (strictly hidden from employee)
                  </span>
                </label>

                <button
                  type="submit"
                  disabled={savingNote}
                  className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold disabled:opacity-60"
                >
                  <MessageSquarePlus className="h-4 w-4" />
                  <span>{savingNote ? "Saving Note..." : "Add Note"}</span>
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* Right Column: Triage & Assignment Controls */}
        <div className="space-y-6">
          <form
            onSubmit={handleSaveChanges}
            className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4"
          >
            <h2 className="text-base font-semibold text-slate-900">
              Ticket Triage & Assignment
            </h2>

            <div>
              <label
                htmlFor="admin-assign-select"
                className="block text-xs font-semibold text-slate-700 mb-1.5"
              >
                Assigned Support Agent
              </label>
              <select
                id="admin-assign-select"
                value={assignedAdminId}
                onChange={(e) => setAssignedAdminId(e.target.value)}
                className="w-full px-3 py-2.5 rounded-lg border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-600"
              >
                <option value="">Unassigned</option>
                {agents.map((agent) => (
                  <option key={agent.id} value={agent.id}>
                    {agent.full_name} ({agent.department || "IT"})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="admin-status-select"
                className="block text-xs font-semibold text-slate-700 mb-1.5"
              >
                Ticket Status
              </label>
              <select
                id="admin-status-select"
                value={statusVal}
                onChange={(e) => setStatusVal(e.target.value)}
                className="w-full px-3 py-2.5 rounded-lg border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-600"
              >
                {TICKET_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="admin-priority-select"
                className="block text-xs font-semibold text-slate-700 mb-1.5"
              >
                Priority Level
              </label>
              <select
                id="admin-priority-select"
                value={priorityVal}
                onChange={(e) => setPriorityVal(e.target.value)}
                className="w-full px-3 py-2.5 rounded-lg border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-600"
              >
                {TICKET_PRIORITIES.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="submit"
              disabled={savingMeta}
              className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold shadow-sm disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              <span>{savingMeta ? "Updating..." : "Save Ticket Updates"}</span>
            </button>
          </form>

          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-3 text-xs">
            <h3 className="text-sm font-semibold text-slate-900">Timestamps</h3>
            <div className="flex items-center justify-between text-slate-600">
              <span className="flex items-center gap-1.5 text-slate-400">
                <Calendar className="h-3.5 w-3.5" />
                Created
              </span>
              <span className="font-medium text-slate-800">
                {formatDateTime(ticket.created_at)}
              </span>
            </div>
            <div className="flex items-center justify-between text-slate-600">
              <span className="flex items-center gap-1.5 text-slate-400">
                <Calendar className="h-3.5 w-3.5" />
                Last Updated
              </span>
              <span className="font-medium text-slate-800">
                {formatDateTime(ticket.updated_at)}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
