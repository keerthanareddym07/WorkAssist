import { useCallback, useEffect, useState } from "react";
import {
  BrainCircuit,
  Building2,
  Calendar,
  CheckCircle2,
  Mail,
  Shield,
} from "lucide-react";
import ErrorBanner from "../../components/ErrorBanner";
import LoadingSpinner from "../../components/LoadingSpinner";
import { getApiErrorMessage } from "../../services/api";
import { getMemoryStatus } from "../../services/chatService";
import { getEmployeeProfile } from "../../services/ticketService";
import { formatDateTime, getInitials } from "../../utils/constants";

export default function EmployeeProfilePage() {
  const [profile, setProfile] = useState(null);
  const [memoryStatus, setMemoryStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadProfile = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [prof, mem] = await Promise.all([
        getEmployeeProfile(),
        getMemoryStatus().catch(() => null),
      ]);
      setProfile(prof);
      setMemoryStatus(mem);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load your profile."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  if (loading) {
    return <LoadingSpinner label="Loading employee profile..." />;
  }

  if (error) {
    return <ErrorBanner message={error} onRetry={loadProfile} />;
  }

  if (!profile) return null;

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Employee Profile</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Your enterprise directory record and isolated Hindsight memory bank.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
        <div className="flex flex-col sm:flex-row sm:items-center gap-4 pb-6 border-b border-slate-100">
          <div className="h-16 w-16 rounded-2xl bg-brand-900 text-white font-bold text-xl flex items-center justify-center shrink-0">
            {getInitials(profile.full_name)}
          </div>
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h2 className="text-xl font-bold text-slate-900">
                {profile.full_name}
              </h2>
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                <CheckCircle2 className="h-3 w-3" />
                {profile.is_active ? "Active" : "Inactive"}
              </span>
            </div>
            <p className="text-sm text-slate-500 mt-0.5">{profile.email}</p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5 pt-6 text-sm">
          <div className="flex items-start gap-3">
            <Mail className="h-4 w-4 text-slate-400 mt-1" />
            <div>
              <p className="text-xs text-slate-400">Work Email</p>
              <p className="font-medium text-slate-900">{profile.email}</p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Building2 className="h-4 w-4 text-slate-400 mt-1" />
            <div>
              <p className="text-xs text-slate-400">Department</p>
              <p className="font-medium text-slate-900">
                {profile.department || "General"}
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Shield className="h-4 w-4 text-slate-400 mt-1" />
            <div>
              <p className="text-xs text-slate-400">Account Role</p>
              <p className="font-medium text-slate-900 capitalize">
                {profile.role}
              </p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Calendar className="h-4 w-4 text-slate-400 mt-1" />
            <div>
              <p className="text-xs text-slate-400">Member Since</p>
              <p className="font-medium text-slate-900">
                {formatDateTime(profile.created_at)}
              </p>
            </div>
          </div>
        </div>
      </div>

      {memoryStatus && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <div className="flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-lg bg-brand-50 text-brand-600 flex items-center justify-center">
                <BrainCircuit className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-semibold text-slate-900">
                  Hindsight Persistent Memory Bank
                </h3>
                <p className="text-xs text-slate-500">
                  Strictly isolated per employee account
                </p>
              </div>
            </div>
            <span
              className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
                memoryStatus.reachable
                  ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                  : "bg-amber-50 text-amber-700 border-amber-200"
              }`}
            >
              {memoryStatus.reachable ? "Service Connected" : "Service Offline"}
            </span>
          </div>

          <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs bg-slate-50 border border-slate-200 rounded-xl p-4">
            <div>
              <p className="text-slate-400">Memory Bank ID</p>
              <p className="font-mono font-semibold text-slate-900 mt-0.5">
                {memoryStatus.bank_id}
              </p>
            </div>
            <div>
              <p className="text-slate-400">Configured Endpoint</p>
              <p className="font-mono text-slate-700 mt-0.5 truncate">
                {memoryStatus.base_url}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
