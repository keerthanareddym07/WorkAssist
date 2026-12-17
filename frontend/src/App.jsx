import { useEffect, useState } from "react";
import { ShieldCheck, Server, BrainCircuit, Ticket } from "lucide-react";
import api from "./services/api";

function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/api/health")
      .then((res) => setHealth(res.data))
      .catch(() =>
        setError("Backend API is not reachable yet on http://localhost:8000.")
      );
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-6">
      <div className="max-w-2xl w-full bg-white rounded-2xl shadow-sm border border-slate-200 p-8">
        <div className="flex items-center gap-3 mb-6">
          <div className="h-11 w-11 rounded-xl bg-brand-900 text-white flex items-center justify-center">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">WorkAssist</h1>
            <p className="text-sm text-slate-500">
              AI-Powered Enterprise Helpdesk System
            </p>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 mb-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-medium text-slate-700">
              <Server className="h-4 w-4 text-brand-600" />
              Backend API Connection
            </div>
            {health ? (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-800">
                Connected ({health.status})
              </span>
            ) : (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800">
                {error ? "Disconnected" : "Checking..."}
              </span>
            )}
          </div>
          {error && <p className="text-xs text-rose-600 mt-2">{error}</p>}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm text-slate-600">
          <div className="p-4 rounded-xl border border-slate-200">
            <div className="flex items-center gap-2 font-semibold text-slate-800 mb-1">
              <BrainCircuit className="h-4 w-4 text-brand-600" />
              Phase 2 Skeleton Ready
            </div>
            <p>
              React, Vite, Tailwind CSS, Lucide icons, and Recharts configured.
            </p>
          </div>
          <div className="p-4 rounded-xl border border-slate-200">
            <div className="flex items-center gap-2 font-semibold text-slate-800 mb-1">
              <Ticket className="h-4 w-4 text-brand-600" />
              Next: Phase 3
            </div>
            <p>
              Database schema, SQLAlchemy models, and demo data seeding.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
