import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  CalendarClock,
  ClipboardCheck,
  FileBarChart2,
  FolderKanban,
  UserCheck,
  Users,
} from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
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

export default function CoordinatorDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await reportsApi.coordinatorDashboard();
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

  if (loading) return <LoadingSkeleton rows={6} />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  const c = data.counts;

  return (
    <div>
      <PageHeader
        title="Coordinator Dashboard"
        subtitle="Real-time overview of project cycles, team approvals, mentor coverage, and deadlines."
        actions={
          <div className="flex flex-wrap gap-2">
            <Link
              to="/coordinator/registrations"
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              Review Registrations ({c.registrations_pending})
            </Link>
            <Link
              to="/coordinator/reports"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <FileBarChart2 className="h-4 w-4" /> Reports & CSV
            </Link>
          </div>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard
          label="Active Cycles"
          value={c.cycles_active}
          hint={`${c.cycles_total} total cycles`}
          icon={CalendarClock}
          tone="blue"
        />
        <StatCard
          label="Pending Approvals"
          value={c.registrations_pending}
          hint={`${c.registrations_approved} approved`}
          icon={ClipboardCheck}
          tone="amber"
        />
        <StatCard
          label="Active Teams"
          value={c.active_teams}
          hint={`${c.unassigned_teams} awaiting mentor`}
          icon={FolderKanban}
          tone="emerald"
        />
        <StatCard
          label="Pending Withdrawals"
          value={c.pending_withdrawals}
          hint={`${c.submissions_total} total submissions`}
          icon={AlertCircle}
          tone={c.pending_withdrawals > 0 ? 'rose' : 'slate'}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <Card className="lg:col-span-2" title="Cycle Activity" subtitle="Registrations, active teams, and submissions per cycle">
          {data.projects_by_cycle.length === 0 ? (
            <p className="py-12 text-center text-xs text-slate-400">Create a project cycle to view analytics.</p>
          ) : (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.projects_by_cycle}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="cycle_name" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="registrations" name="Registrations" fill="#3b82f6" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="teams" name="Teams" fill="#10b981" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="submissions" name="Submissions" fill="#6366f1" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card title="Upcoming Deadlines" subtitle="Next scheduled milestones">
          {data.upcoming_milestones.length === 0 ? (
            <p className="py-8 text-center text-xs text-slate-400">No upcoming deadlines scheduled.</p>
          ) : (
            <div className="space-y-3">
              {data.upcoming_milestones.map((m) => (
                <div key={m.id} className="rounded-xl border border-slate-100 bg-slate-50/70 p-3">
                  <p className="text-sm font-semibold text-slate-900">{m.title}</p>
                  <p className="text-xs text-slate-500">{m.cycle__name}</p>
                  <p className="mt-1 text-xs font-medium text-blue-600">{formatDateTime(m.due_date)}</p>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Card title="Recent Team Registrations" subtitle="Latest proposal updates requiring attention">
        {data.recent_registrations.length === 0 ? (
          <p className="py-6 text-center text-xs text-slate-400">No registrations submitted yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-2.5 pr-4">Title</th>
                  <th className="py-2.5 pr-4">Cycle</th>
                  <th className="py-2.5 pr-4">Leader</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 text-right">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_registrations.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-4 font-semibold text-slate-900">{r.title}</td>
                    <td className="py-2.5 pr-4 text-xs text-slate-600">{r.cycle__name}</td>
                    <td className="py-2.5 pr-4 text-xs text-slate-600">
                      {r.leader__first_name} {r.leader__last_name}
                    </td>
                    <td className="py-2.5 pr-4">
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="py-2.5 text-right text-xs text-slate-500">{formatDateTime(r.updated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
