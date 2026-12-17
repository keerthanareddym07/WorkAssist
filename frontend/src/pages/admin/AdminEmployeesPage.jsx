import { useCallback, useEffect, useMemo, useState } from "react";
import { Building2, CheckCircle2, Mail, Search, Users } from "lucide-react";
import EmptyState from "../../components/EmptyState";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import { listEmployees } from "../../services/adminService";
import { getApiErrorMessage } from "../../services/api";
import { getTickets } from "../../services/ticketService";
import { formatShortDate, getInitials } from "../../utils/constants";

export default function AdminEmployeesPage() {
  const [employees, setEmployees] = useState([]);
  const [ticketCounts, setTicketCounts] = useState({});
  const [search, setSearch] = useState("");
  const [departmentFilter, setDepartmentFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDirectory = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [empData, ticketsData] = await Promise.all([
        listEmployees(),
        getTickets().catch(() => []),
      ]);
      const counts = {};
      for (const t of ticketsData) {
        counts[t.employee_id] = (counts[t.employee_id] || 0) + 1;
      }
      setEmployees(empData);
      setTicketCounts(counts);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load employee directory."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDirectory();
  }, [loadDirectory]);

  const departments = useMemo(() => {
    const set = new Set();
    employees.forEach((emp) => {
      if (emp.department) set.add(emp.department);
    });
    return Array.from(set).sort();
  }, [employees]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return employees.filter((emp) => {
      if (departmentFilter && emp.department !== departmentFilter) {
        return false;
      }
      if (!q) return true;
      return (
        emp.full_name.toLowerCase().includes(q) ||
        emp.email.toLowerCase().includes(q) ||
        (emp.department || "").toLowerCase().includes(q)
      );
    });
  }, [employees, search, departmentFilter]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Employee Directory
        </h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Registered enterprise employees and their support ticket activity.
        </p>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadDirectory} />}

      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by employee name, email, or department..."
            className="w-full pl-10 pr-3.5 py-2 rounded-lg border border-slate-200 text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-600"
          />
        </div>

        <select
          value={departmentFilter}
          onChange={(e) => setDepartmentFilter(e.target.value)}
          aria-label="Filter by department"
          className="px-3 py-2 rounded-lg border border-slate-200 bg-white text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-600"
        >
          <option value="">All Departments</option>
          {departments.map((dept) => (
            <option key={dept} value={dept}>
              {dept}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading employee directory..." />
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No employees found"
          description="No registered employees match your current search or department filter."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((emp) => (
            <div
              key={emp.id}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="h-11 w-11 rounded-xl bg-brand-100 text-brand-800 font-bold text-sm flex items-center justify-center shrink-0">
                    {getInitials(emp.full_name)}
                  </div>
                  <div className="min-w-0">
                    <h3 className="text-sm font-bold text-slate-900 truncate">
                      {emp.full_name}
                    </h3>
                    <p className="text-xs text-slate-500 flex items-center gap-1 truncate mt-0.5">
                      <Building2 className="h-3 w-3 shrink-0" />
                      {emp.department || "General"}
                    </p>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200 shrink-0">
                  <CheckCircle2 className="h-3 w-3" />
                  {emp.is_active ? "Active" : "Inactive"}
                </span>
              </div>

              <div className="text-xs text-slate-600 space-y-1.5 pt-2 border-t border-slate-100">
                <p className="flex items-center gap-1.5 truncate">
                  <Mail className="h-3.5 w-3.5 text-slate-400 shrink-0" />
                  <span className="truncate">{emp.email}</span>
                </p>
                <div className="flex items-center justify-between pt-1">
                  <span className="text-slate-400">
                    Joined {formatShortDate(emp.created_at)}
                  </span>
                  <span className="font-semibold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
                    {ticketCounts[emp.id] || 0} ticket
                    {(ticketCounts[emp.id] || 0) === 1 ? "" : "s"}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
