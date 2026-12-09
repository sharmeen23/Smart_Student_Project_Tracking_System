import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BookOpen, CheckCircle2, Clock } from 'lucide-react';
import { milestonesApi, submissionsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  PageHeader,
  StatusBadge,
  formatDateTime,
} from '../../components/ui';

export default function StudentMilestonesPage() {
  const [milestones, setMilestones] = useState([]);
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [mRes, sRes] = await Promise.all([
        milestonesApi.list({ page_size: 100 }),
        submissionsApi.list({ page_size: 100 }),
      ]);
      setMilestones(mRes.data.results || []);
      setSubmissions(sRes.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div>
      <PageHeader
        title="Milestones & Deadlines"
        subtitle="Track scheduled deliverables and submission deadlines for your project cycle."
        actions={
          <Link to="/student/submissions" className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
            Upload Submission
          </Link>
        }
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : milestones.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No milestones available"
          description="Milestones appear once your team is approved and your Coordinator creates deadlines."
        />
      ) : (
        <div className="space-y-3">
          {milestones.map((m) => {
            const latestSub = submissions.find((s) => s.milestone === m.id);
            return (
              <Card key={m.id}>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div
                      className={`mt-0.5 rounded-xl p-2 ${
                        latestSub?.status === 'APPROVED'
                          ? 'bg-emerald-50 text-emerald-600'
                          : m.is_overdue
                          ? 'bg-rose-50 text-rose-600'
                          : 'bg-blue-50 text-blue-600'
                      }`}
                    >
                      {latestSub?.status === 'APPROVED' ? (
                        <CheckCircle2 className="h-5 w-5" />
                      ) : (
                        <Clock className="h-5 w-5" />
                      )}
                    </div>
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-bold text-blue-600">Milestone #{m.order}</span>
                        <h3 className="text-sm font-bold text-slate-900">{m.title}</h3>
                        {latestSub ? (
                          <StatusBadge status={latestSub.status} label={`v${latestSub.version} • ${latestSub.status}`} />
                        ) : (
                          <StatusBadge status={m.is_overdue ? 'EXPIRED' : 'PENDING'} label={m.is_overdue ? 'Overdue' : 'Not Submitted'} />
                        )}
                      </div>
                      <p className="mt-1 text-xs text-slate-500">
                        Due: {formatDateTime(m.due_date)} • Weightage: {m.weightage}%
                      </p>
                      {m.description && <p className="mt-1.5 text-xs text-slate-600">{m.description}</p>}
                    </div>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
