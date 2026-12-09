import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Award, CalendarClock, FileCheck2, Users } from 'lucide-react';
import { reportsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import {
  Card,
  ErrorState,
  LoadingSkeleton,
  PageHeader,
  StatCard,
  StatusBadge,
  formatDateTime,
} from '../../components/ui';

export default function MentorDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await reportsApi.mentorDashboard();
      setData(res.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  const c = data.counts;

  return (
    <div>
      <PageHeader
        title="Mentor Dashboard"
        subtitle="Supervise assigned teams, review milestone submissions, and submit evaluations."
        actions={
          <div className="flex gap-2">
            <Link to="/mentor/submissions" className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">
              Review Submissions ({c.pending_submissions})
            </Link>
            <Link to="/mentor/evaluations" className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50">
              Evaluate Teams
            </Link>
          </div>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard label="Assigned Teams" value={c.assigned_teams} icon={Users} tone="blue" />
        <StatCard label="Pending Reviews" value={c.pending_submissions} hint={`${c.total_submissions} total`} icon={FileCheck2} tone="amber" />
        <StatCard label="Evaluations Submitted" value={c.evaluations_submitted} icon={Award} tone="emerald" />
        <StatCard label="Upcoming Deadlines" value={c.upcoming_deadlines} icon={CalendarClock} tone="indigo" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Recent Submissions" subtitle="Latest uploads from your supervised teams">
          {data.recent_submissions.length === 0 ? (
            <p className="py-8 text-center text-xs text-slate-400">No submissions yet.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.recent_submissions.map((s) => (
                <div key={s.id} className="flex items-center justify-between py-3 text-xs">
                  <div>
                    <p className="font-semibold text-slate-900">
                      {s.title} <span className="text-blue-600">v{s.version}</span>
                    </p>
                    <p className="text-slate-500">
                      {s.team__name} • {s.milestone__title}
                    </p>
                  </div>
                  <StatusBadge status={s.status} />
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card title="Upcoming Milestones" subtitle="Deadlines across your teams' project cycles">
          {data.upcoming_milestones.length === 0 ? (
            <p className="py-8 text-center text-xs text-slate-400">No upcoming deadlines.</p>
          ) : (
            <div className="space-y-3">
              {data.upcoming_milestones.map((m) => (
                <div key={m.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs">
                  <p className="font-semibold text-slate-900">{m.title}</p>
                  <p className="text-slate-500">{m.cycle__name}</p>
                  <p className="mt-1 font-medium text-blue-600">{formatDateTime(m.due_date)}</p>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
