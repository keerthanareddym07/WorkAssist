import { Loader2 } from "lucide-react";

export default function LoadingSpinner({ label = "Loading...", size = "md" }) {
  const sizeClass =
    size === "sm" ? "h-4 w-4" : size === "lg" ? "h-8 w-8" : "h-6 w-6";

  return (
    <div className="flex flex-col items-center justify-center gap-2.5 py-8 text-slate-500">
      <Loader2 className={`${sizeClass} animate-spin text-brand-600`} />
      {label && <p className="text-sm font-medium">{label}</p>}
    </div>
  );
}
