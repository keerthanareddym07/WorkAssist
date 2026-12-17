export default function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accentClass = "bg-brand-50 text-brand-600",
}) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex items-start justify-between gap-4">
      <div>
        <p className="text-sm font-medium text-slate-500">{title}</p>
        <p className="text-2xl font-bold text-slate-900 mt-1.5 tabular-nums">
          {value}
        </p>
        {subtitle && (
          <p className="text-xs text-slate-500 mt-1">{subtitle}</p>
        )}
      </div>
      {Icon && (
        <div
          className={`h-10 w-10 rounded-lg flex items-center justify-center shrink-0 ${accentClass}`}
        >
          <Icon className="h-5 w-5" />
        </div>
      )}
    </div>
  );
}
