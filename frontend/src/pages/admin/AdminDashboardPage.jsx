import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertOctagon,
  ArrowRight,
  CheckCircle2,
  Clock,
  FolderOpen,
  Ticket,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import StatCard from "../../components/StatCard";
import {
  CategoryBadge,
  PriorityBadge,
  StatusBadge,
} from "../../components/StatusBadge";
import {
  getAnalyticsByCategory,
  getAnalyticsByStatus,
  getAnalyticsSummary,
  getAnalyticsTrends,
} from "../../services/adminService";
import { getApiErrorMessage } from "../../services/api";
import { getTickets } from "../../services/ticketService";
import { formatShortDate } from "../../utils/constants";

const STATUS_COLORS = {
  Open: "#3b82f6",
  "In Progress": "#f59e0b",
  Pending: "#8b5cf6",
  Resolved: "#10b981",
  Closed: "#64748b",
};

export default function AdminDashboardPage() {
  const [summary, setSummary] = useState(null);
  const [byCategory, setByCategory] = useState([]);
  const [byStatus, setByStatus] = useState([]);
  const [trends, setTrends] = useState([]);
  const [recentTickets, setRecentTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [sumData, catData, statData, trendData, ticketData] =
        await Promise.all([
          getAnalyticsSummary(),
          getAnalyticsByCategory(),
          getAnalyticsByStatus(),
          getAnalyticsTrends(7),
          getTickets(),
        ]);
      setSummary(sumData);
      setByCategory(catData);
      setByStatus(statData.filter((s) => s.count > 0 || s.status === "Open"));
      setTrends(
        trendData.map((pt) => ({
          ...pt,
          label: pt.date.slice(5),
        }))
      );
      setRecentTickets(ticketData.slice(0, 6));
    } catch (err) {
      setError(
        getApiErrorMessage(err, "Unable to load administrator analytics.")
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  if (loading) {
    return <LoadingSpinner label="Loading helpdesk analytics..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Helpdesk Analytics Dashboard
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Live ticket metrics, category breakdown, and operational workload.
          </p>
        </div>

        <Link
          to="/admin/tickets"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold shadow-sm self-start sm:self-auto"
        >
          <span>Open Ticket Queue</span>
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadAnalytics} />}

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <StatCard
          title="Total Tickets"
          value={summary?.total_tickets ?? 0}
          icon={Ticket}
          accentClass="bg-brand-50 text-brand-600"
        />
        <StatCard
          title="Open"
          value={summary?.open_tickets ?? 0}
          icon={FolderOpen}
          accentClass="bg-blue-50 text-blue-600"
        />
        <StatCard
          title="In Progress"
          value={summary?.in_progress_tickets ?? 0}
          icon={Clock}
          accentClass="bg-amber-50 text-amber-600"
        />
        <StatCard
          title="Resolved"
          value={summary?.resolved_tickets ?? 0}
          icon={CheckCircle2}
          accentClass="bg-emerald-50 text-emerald-600"
        />
        <StatCard
          title="Critical"
          value={summary?.critical_tickets ?? 0}
          icon={AlertOctagon}
          accentClass="bg-rose-50 text-rose-600"
        />
        <StatCard
          title="Employees"
          value={summary?.total_employees ?? 0}
          icon={Users}
          accentClass="bg-indigo-50 text-indigo-600"
        />
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 7-Day Ticket Trend */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-slate-900">
              7-Day Ticket Volume Trend
            </h2>
            <p className="text-xs text-slate-500">
              Daily tickets created across the organization
            </p>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={trends}
                margin={{ top: 10, right: 16, left: -16, bottom: 0 }}
              >
                <defs>
                  <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#4f46e5" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#4f46e5" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="label"
                  tick={{ fontSize: 12, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 12, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    borderRadius: "10px",
                    border: "1px solid #e2e8f0",
                    fontSize: "12px",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="count"
                  name="Tickets"
                  stroke="#4f46e5"
                  strokeWidth={2.5}
                  fill="url(#trendGrad)"
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Status Distribution Donut */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-slate-900">
              Tickets by Status
            </h2>
            <p className="text-xs text-slate-500">
              Active workload distribution across states
            </p>
          </div>
          <div className="h-64 w-full flex flex-col sm:flex-row items-center">
            <div className="w-full sm:w-2/3 h-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={byStatus}
                    dataKey="count"
                    nameKey="status"
                    innerRadius={52}
                    outerRadius={82}
                    paddingAngle={3}
                    isAnimationActive={false}
                  >
                    {byStatus.map((entry) => (
                      <Cell
                        key={entry.status}
                        fill={STATUS_COLORS[entry.status] || "#4f46e5"}
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      borderRadius: "10px",
                      border: "1px solid #e2e8f0",
                      fontSize: "12px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="w-full sm:w-1/3 space-y-2 text-xs pl-2">
              {byStatus.map((entry) => (
                <div
                  key={entry.status}
                  className="flex items-center justify-between gap-2"
                >
                  <span className="flex items-center gap-2 text-slate-700">
                    <span
                      className="h-2.5 w-2.5 rounded-full shrink-0"
                      style={{
                        backgroundColor:
                          STATUS_COLORS[entry.status] || "#4f46e5",
                      }}
                    />
                    {entry.status}
                  </span>
                  <span className="font-semibold text-slate-900 tabular-nums">
                    {entry.count}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Category Breakdown BarChart */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-slate-900">
              Tickets by Category
            </h2>
            <p className="text-xs text-slate-500">
              Volume grouped by IT support domain
            </p>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={byCategory}
                margin={{ top: 10, right: 20, left: -12, bottom: 8 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="category"
                  interval={0}
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 12, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    borderRadius: "10px",
                    border: "1px solid #e2e8f0",
                    fontSize: "12px",
                  }}
                />
                <Bar
                  dataKey="count"
                  name="Tickets"
                  fill="#4f46e5"
                  radius={[6, 6, 0, 0]}
                  maxBarSize={48}
                  isAnimationActive={false}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Tickets Preview */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Recent Helpdesk Tickets
            </h2>
            <p className="text-xs text-slate-500">
              Click any ticket to assign an agent, update status, or add
              internal notes
            </p>
          </div>
          <Link
            to="/admin/tickets"
            className="text-xs font-semibold text-brand-600 hover:text-brand-700 inline-flex items-center gap-1"
          >
            All tickets <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">ID</th>
                <th className="py-3 px-4">Title</th>
                <th className="py-3 px-4">Requester</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Priority</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Assignee</th>
                <th className="py-3 px-4">Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {recentTickets.map((ticket) => (
                <tr key={ticket.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 whitespace-nowrap">
                    <Link
                      to={`/admin/tickets/${ticket.id}`}
                      className="font-mono text-xs font-semibold text-brand-700 bg-brand-50 px-2.5 py-1 rounded hover:bg-brand-100"
                    >
                      {ticket.ticket_code}
                    </Link>
                  </td>
                  <td className="py-3 px-4 max-w-xs">
                    <Link
                      to={`/admin/tickets/${ticket.id}`}
                      className="font-semibold text-slate-900 hover:text-brand-700 line-clamp-1"
                    >
                      {ticket.title}
                    </Link>
                  </td>
                  <td className="py-3 px-4 whitespace-nowrap text-xs text-slate-700">
                    {ticket.employee_name || "Employee"}
                  </td>
                  <td className="py-3 px-4 whitespace-nowrap">
                    <CategoryBadge category={ticket.category} />
                  </td>
                  <td className="py-3 px-4 whitespace-nowrap">
                    <PriorityBadge priority={ticket.priority} />
                  </td>
                  <td className="py-3 px-4 whitespace-nowrap">
                    <StatusBadge status={ticket.status} />
                  </td>
                  <td className="py-3 px-4 whitespace-nowrap text-xs text-slate-600">
                    {ticket.assigned_admin_name || "Unassigned"}
                  </td>
                  <td className="py-3 px-4 whitespace-nowrap text-xs text-slate-500">
                    {formatShortDate(ticket.created_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
