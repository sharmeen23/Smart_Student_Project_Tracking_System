import { useEffect, useState } from 'react';
import { FolderKanban, UserCheck, XCircle } from 'lucide-react';
import { projectsApi, registrationsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  Modal,
  PageHeader,
  StatusBadge,
} from '../../components/ui';

export default function StudentProjectPage() {
  const { user } = useAuth();
  const toast = useToast();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [wrProject, setWrProject] = useState(null);
  const [reason, setReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await projectsApi.list({ page_size: 20 });
      setProjects(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleRequestWithdrawal = async (e) => {
    e.preventDefault();
    if (!wrProject) return;
    setSubmitting(true);
    try {
      await registrationsApi.requestWithdrawal(wrProject.registration, { reason });
      toast.success('Formal withdrawal request sent to Coordinator.');
      setWrProject(null);
      setReason('');
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="My Project & Team"
        subtitle="Official approved project scope, team roster, and assigned mentor."
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : projects.length === 0 ? (
        <EmptyState
          icon={FolderKanban}
          title="No approved project yet"
          description="Your official project and team appear here once your registration is approved by the Coordinator."
        />
      ) : (
        <div className="space-y-6">
          {projects.map((p) => {
            const isLeader = p.team?.leader?.id === user?.id;
            return (
              <Card key={p.id}>
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <span className="text-xs font-bold text-blue-600">
                      {p.team?.name} • {p.cycle_name}
                    </span>
                    <h2 className="mt-0.5 text-xl font-bold text-slate-900">{p.title}</h2>
                    <p className="text-xs text-slate-500">
                      Domain: {p.domain} • Tech Stack: {p.tech_stack}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={p.status} />
                    {isLeader && p.status === 'ACTIVE' && (
                      <button
                        type="button"
                        onClick={() => setWrProject(p)}
                        className="inline-flex items-center gap-1 rounded-xl border border-rose-200 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Request Withdrawal
                      </button>
                    )}
                  </div>
                </div>

                <div className="mt-5 grid grid-cols-1 lg:grid-cols-3 gap-4 text-xs">
                  <div className="lg:col-span-2 space-y-3 rounded-xl bg-slate-50 p-4">
                    <div>
                      <p className="font-semibold text-slate-800">Problem Statement</p>
                      <p className="mt-0.5 text-slate-600">{p.problem_statement}</p>
                    </div>
                    <div>
                      <p className="font-semibold text-slate-800">Abstract</p>
                      <p className="mt-0.5 text-slate-600">{p.abstract}</p>
                    </div>
                    <div>
                      <p className="font-semibold text-slate-800">Proposed Solution</p>
                      <p className="mt-0.5 text-slate-600">{p.proposed_solution}</p>
                    </div>
                  </div>

                  <div className="space-y-4">
                    <div className="rounded-xl border border-slate-200 p-4">
                      <p className="flex items-center gap-1.5 font-semibold text-slate-800 mb-2">
                        <UserCheck className="h-4 w-4 text-blue-600" /> Assigned Mentor
                      </p>
                      {p.team?.active_mentor ? (
                        <div>
                          <p className="font-bold text-slate-900">{p.team.active_mentor.mentor.full_name}</p>
                          <p className="text-slate-500">{p.team.active_mentor.mentor.email}</p>
                          {p.team.active_mentor.mentor.department && (
                            <p className="text-slate-500">{p.team.active_mentor.mentor.department}</p>
                          )}
                        </div>
                      ) : (
                        <p className="text-slate-400">Mentor assignment pending.</p>
                      )}
                    </div>

                    <div className="rounded-xl border border-slate-200 p-4">
                      <p className="font-semibold text-slate-800 mb-2">Official Team Members</p>
                      <div className="space-y-1.5">
                        {p.team?.active_members?.map((m) => (
                          <div key={m.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-2.5 py-1.5">
                            <span className="font-medium text-slate-800">{m.student.full_name}</span>
                            <span className="font-mono text-[11px] text-slate-500">
                              {m.student.enrollment_number} {m.is_leader ? '• Leader' : ''}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <Modal open={Boolean(wrProject)} onClose={() => setWrProject(null)} title="Request Project Withdrawal">
        <form onSubmit={handleRequestWithdrawal} className="space-y-4">
          <p className="text-xs text-slate-600">
            Approved projects require Coordinator approval for withdrawal. Submit your formal reason below.
          </p>
          <textarea
            rows={3}
            required
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Explain why your team is requesting withdrawal..."
            className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setWrProject(null)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button type="submit" disabled={submitting} className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white">
              {submitting ? 'Submitting...' : 'Submit Request'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
