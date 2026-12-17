import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Calendar,
  MessageSquare,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/StatusBadge";
import { getApiErrorMessage } from "../../services/api";
import { getTicketById } from "../../services/ticketService";
import { formatDateTime } from "../../utils/constants";

export default function TicketDetailsPage() {
  const { ticketId } = useParams();
  const [ticket, setTicket] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadTicket = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getTicketById(ticketId);
      setTicket(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load ticket details."));
    } finally {
      setLoading(false);
    }
  }, [ticketId]);

  useEffect(() => {
    loadTicket();
  }, [loadTicket]);

  if (loading) {
    return <LoadingSpinner label="Loading ticket details..." />;
  }

  if (error) {
    return (
      <div className="space-y-4">
        <Link
          to="/employee/tickets"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to My Tickets
        </Link>
        <ErrorBanner message={error} onRetry={loadTicket} />
      </div>
    );
  }

  if (!ticket) return null;

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <Link
          to="/employee/tickets"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to My Tickets
        </Link>

        {ticket.conversation_id && (
          <Link
            to={`/employee/chat/${ticket.conversation_id}`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700"
          >
            <MessageSquare className="h-3.5 w-3.5 text-brand-600" />
            View Linked AI Conversation
          </Link>
        )}
      </div>

      {/* Ticket Summary Card */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-mono text-xs font-bold text-brand-700 bg-brand-50 px-2.5 py-1 rounded-md">
                {ticket.ticket_code}
              </span>
              <CategoryBadge category={ticket.category} />
            </div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 mt-2.5">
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
            Issue Description
          </p>
          <p className="text-sm text-slate-800 whitespace-pre-wrap leading-relaxed">
            {ticket.description}
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2 border-t border-slate-100 text-xs">
          <div className="flex items-center gap-2.5 text-slate-600">
            <UserCheck className="h-4 w-4 text-slate-400 shrink-0" />
            <div>
              <p className="text-slate-400">Assigned Support Agent</p>
              <p className="font-semibold text-slate-900">
                {ticket.assigned_admin_name || "Awaiting assignment"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 text-slate-600">
            <Calendar className="h-4 w-4 text-slate-400 shrink-0" />
            <div>
              <p className="text-slate-400">Created</p>
              <p className="font-semibold text-slate-900">
                {formatDateTime(ticket.created_at)}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 text-slate-600">
            <Calendar className="h-4 w-4 text-slate-400 shrink-0" />
            <div>
              <p className="text-slate-400">Last Updated</p>
              <p className="font-semibold text-slate-900">
                {formatDateTime(ticket.updated_at)}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Public Support Updates (Internal admin notes are filtered out by backend) */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
        <div className="flex items-center gap-2 mb-4">
          <ShieldCheck className="h-4 w-4 text-brand-600" />
          <h2 className="text-base font-semibold text-slate-900">
            Support Updates
          </h2>
        </div>

        {!ticket.notes?.length ? (
          <p className="text-sm text-slate-500">
            No public updates from IT support yet. You can check back here as
            your ticket status progresses.
          </p>
        ) : (
          <div className="space-y-3">
            {ticket.notes.map((note) => (
              <div
                key={note.id}
                className="rounded-xl border border-slate-200 bg-slate-50 p-4"
              >
                <div className="flex items-center justify-between gap-2 text-xs text-slate-500 mb-1.5">
                  <span className="font-semibold text-slate-800">
                    {note.author_name || "IT Support"}
                  </span>
                  <span>{formatDateTime(note.created_at)}</span>
                </div>
                <p className="text-sm text-slate-700 whitespace-pre-wrap">
                  {note.note}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
