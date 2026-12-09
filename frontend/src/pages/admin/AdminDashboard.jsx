import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MailCheck, MailPlus, ShieldCheck, UserCheck, Users } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { accountsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { Card, ErrorState, LoadingSkeleton, PageHeader, StatCard } from '../../components/ui';

const PIE_COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#94a3b8'];

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await accountsApi.getStats();
      setStats(res.data);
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

  const roleData = [
    { role: 'Admins', count: stats.users.by_role.ADMIN },
    { role: 'Coordinators', count: stats.users.by_role.COORDINATOR },
    { role: 'Mentors', count: stats.users.by_role.MENTOR },
    { role: 'Students', count: stats.users.by_role.STUDENT },
  ];

  const invData = [
    { name: 'Pending', value: stats.invitations.pending },
    { name: 'Used', value: stats.invitations.used },
    { name: 'Expired', value: stats.invitations.expired },
    { name: 'Revoked', value: stats.invitations.revoked },
  ].filter((d) => d.value > 0);

  return (
    <div>
      <PageHeader
        title="Admin Dashboard"
        subtitle="System-wide user directory, role distribution, and onboarding invitations."
        actions={
          <div className="flex gap-2">
            <Link
              to="/admin/users"
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Manage Users
            </Link>
            <Link
              to="/admin/invitations"
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <MailPlus className="h-4 w-4" /> Invite User
            </Link>
          </div>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard label="Total Users" value={stats.users.total} hint={`${stats.users.active} active`} icon={Users} tone="blue" />
        <StatCard
          label="Active Accounts"
          value={stats.users.active}
          hint={`${stats.users.inactive} inactive`}
          icon={UserCheck}
          tone="emerald"
        />
        <StatCard
          label="Pending Invites"
          value={stats.invitations.pending}
          hint={`${stats.invitations.total} total sent`}
          icon={MailPlus}
          tone="amber"
        />
        <StatCard
          label="Accepted Invites"
          value={stats.invitations.used}
          hint={`${stats.invitations.expired} expired`}
          icon={MailCheck}
          tone="indigo"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Users by Role" subtitle="Live counts from database user records">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={roleData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="role" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#2563eb" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Invitation Status Breakdown" subtitle="Single-use onboarding token status">
          {invData.length === 0 ? (
            <div className="flex h-72 items-center justify-center text-xs text-slate-400">
              No invitations sent yet.
            </div>
          ) : (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={invData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label>
                    {invData.map((_, idx) => (
                      <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
