const STATUS_STYLES = {
  Open: "bg-blue-50 text-blue-700 border-blue-200",
  "In Progress": "bg-amber-50 text-amber-700 border-amber-200",
  Pending: "bg-purple-50 text-purple-700 border-purple-200",
  Resolved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  Closed: "bg-slate-100 text-slate-700 border-slate-200",
};

const PRIORITY_STYLES = {
  Low: "bg-slate-100 text-slate-700 border-slate-200",
  Medium: "bg-sky-50 text-sky-700 border-sky-200",
  High: "bg-orange-50 text-orange-700 border-orange-200",
  Critical: "bg-rose-50 text-rose-700 border-rose-200",
};

const CATEGORY_STYLES = {
  Hardware: "bg-indigo-50 text-indigo-700 border-indigo-200",
  Software: "bg-cyan-50 text-cyan-700 border-cyan-200",
  Network: "bg-teal-50 text-teal-700 border-teal-200",
  "Account and Access": "bg-violet-50 text-violet-700 border-violet-200",
  Email: "bg-amber-50 text-amber-700 border-amber-200",
  Other: "bg-slate-100 text-slate-700 border-slate-200",
};

export function StatusBadge({ status }) {
  const style =
    STATUS_STYLES[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${style}`}
    >
      {status}
    </span>
  );
}

export function PriorityBadge({ priority }) {
  const style =
    PRIORITY_STYLES[priority] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${style}`}
    >
      {priority}
    </span>
  );
}

export function CategoryBadge({ category }) {
  const style =
    CATEGORY_STYLES[category] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-medium border ${style}`}
    >
      {category}
    </span>
  );
}
