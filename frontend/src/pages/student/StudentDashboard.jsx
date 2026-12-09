import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Award, CalendarClock, ClipboardCheck, FolderKanban, Upload, UserCheck } from 'lucide-react';
import { reportsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import {
  Card,
  ErrorState,
  LoadingSkeleton,
  PageHeader,
  StatCard,
  formatDateTime,
} from '../../components/ui';

export default function StudentDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await reportsApi.studentDashboard();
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
        title="Student Dashboard"
        subtitle="Track your team registration, assigned mentor, project milestones, submissions, and marks."
        actions={
          !data.active_team ? (
            <Link
              to="/student/registrations"
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              Register Project Team
            </Link>
          ) : (
            <Link
              to="/student/submissions"
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <Upload className="h-4 w-4" /> Submit Work
            </Link>
          )
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard label="Active Cycles" value={c.active_cycles} icon={CalendarClock} tone="blue" />
        <StatCard label="My Registrations" value={c.my_registrations} icon={ClipboardCheck} tone="indigo" />
        <StatCard label="Team Submissions" value={c.submissions_count} icon={Upload} tone="emerald" />
        <StatCard label="Upcoming Deadlines" value={c.upcoming_deadlines} icon={Award} tone="amber" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card title="Active Project & Team" className="lg:col-span-2">
          {!data.active_team ? (
            <div className="py-6 text-center">
              <FolderKanban className="mx-auto h-8 w-8 text-slate-300 mb-2" />
              <p className="text-sm font-semibold text-slate-800">No approved team yet</p>
              <p className="mt-1 text-xs text-slate-500">
                Create or join a team registration in an open project cycle.
              </p>
              <Link
                to="/student/registrations"
                className="mt-3 inline-block rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white"
              >
                Go to Team Registration
              </Link>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="rounded-xl bg-blue-50/70 border border-blue-100 p-4">
                <p className="text-xs font-bold text-blue-600">
                  {data.active_team.name} • {data.active_team.cycle_name}
                </p>
                <h3 className="mt-1 text-lg font-bold text-slate-900">{data.active_team.project_title}</h3>
                <p className="text-xs text-slate-600">
                  Domain: {data.active_team.project_domain} • {data.active_team.member_count} members
                  {data.active_team.is_leader ? ' • You are Team Leader' : ''}
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="rounded-xl border border-slate-200 p-3.5 text-xs">
                  <p className="flex items-center gap-1.5 font-semibold text-slate-700">
                    <UserCheck className="h-4 w-4 text-blue-600" /> Assigned Mentor
                  </p>
                  {data.assigned_mentor ? (
                    <div className="mt-2">
                      <p className="font-bold text-slate-900">{data.assigned_mentor.full_name}</p>
                      <p className="text-slate-500">{data.assigned_mentor.email}</p>
                    </div>
                  ) : (
                    <p className="mt-2 text-slate-400">Pending coordinator assignment</p>
                  )}
                </div>

                <div className="rounded-xl border border-slate-200 p-3.5 text-xs">
                  <p className="flex items-center gap-1.5 font-semibold text-slate-700">
                    <Award className="h-4 w-4 text-emerald-600" /> Published Marks
                  </p>
                  <div className="mt-2 space-y-1">
                    <p>
                      Team:{' '}
                      <span className="font-bold text-slate-900">
                        {data.marks?.team
                          ? `${data.marks.team.total_marks} / ${data.marks.team.max_total_marks}`
                          : 'Pending'}
                      </span>
                    </p>
                    <p>
                      Individual:{' '}
                      <span className="font-bold text-slate-900">
                        {data.marks?.individual
                          ? `${data.marks.individual.total_marks} / ${data.marks.individual.max_total_marks}`
                          : 'Pending'}
                      </span>
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}
        </Card>

        <Card title="Upcoming Deadlines">
          {data.upcoming_milestones.length === 0 ? (
            <p className="py-8 text-center text-xs text-slate-400">No upcoming deadlines.</p>
          ) : (
            <div className="space-y-3">
              {data.upcoming_milestones.map((m) => (
                <div key={m.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs">
                  <p className="font-semibold text-slate-900">{m.title}</p>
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
