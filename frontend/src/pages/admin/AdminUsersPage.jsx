import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Plus, Power, Search, Users } from 'lucide-react';
import { accountsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import {
  Card,
  ConfirmDialog,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  Modal,
  PageHeader,
  PaginationControls,
  StatusBadge,
} from '../../components/ui';

const createUserSchema = z.object({
  email: z.string().email('Valid email required'),
  first_name: z.string().min(1, 'First name required'),
  last_name: z.string().min(1, 'Last name required'),
  role: z.enum(['ADMIN', 'COORDINATOR', 'MENTOR', 'STUDENT']),
  enrollment_number: z.string().optional(),
  department: z.string().optional(),
  password: z.string().min(8, 'Minimum 8 characters'),
});

export default function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const toast = useToast();

  const [users, setUsers] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [createOpen, setCreateOpen] = useState(false);
  const [confirmUser, setConfirmUser] = useState(null);
  const [toggling, setToggling] = useState(false);

  const form = useForm({
    resolver: zodResolver(createUserSchema),
    defaultValues: { role: 'STUDENT' },
  });

  const selectedRole = form.watch('role');

  const load = async (targetPage = page) => {
    setLoading(true);
    setError('');
    try {
      const params = { page: targetPage };
      if (search.trim()) params.search = search.trim();
      if (roleFilter) params.role = roleFilter;
      const res = await accountsApi.listUsers(params);
      setUsers(res.data.results || []);
      setCount(res.data.count || 0);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(page);
  }, [page, roleFilter]);

  const handleCreate = async (values) => {
    try {
      await accountsApi.createUser({
        ...values,
        enrollment_number: values.role === 'STUDENT' ? values.enrollment_number : null,
      });
      toast.success('User created successfully.');
      setCreateOpen(false);
      form.reset({ role: 'STUDENT' });
      load(1);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const handleToggleActive = async () => {
    if (!confirmUser) return;
    setToggling(true);
    try {
      await accountsApi.toggleUserActive(confirmUser.id);
      toast.success(`Account ${confirmUser.is_active ? 'deactivated' : 'activated'}.`);
      setConfirmUser(null);
      load(page);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setToggling(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="User Management"
        subtitle="Manage Admins, Coordinators, Mentors, and Students."
        actions={
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" /> Create User Directly
          </button>
        }
      />

      <Card>
        <div className="mb-4 flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && load(1)}
              placeholder="Search name, email, or enrollment..."
              className="w-full rounded-xl border border-slate-200 pl-9 pr-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
            />
          </div>
          <select
            value={roleFilter}
            onChange={(e) => {
              setPage(1);
              setRoleFilter(e.target.value);
            }}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white focus:border-blue-500 focus:outline-none"
          >
            <option value="">All Roles</option>
            <option value="ADMIN">Admin</option>
            <option value="COORDINATOR">Coordinator</option>
            <option value="MENTOR">Mentor</option>
            <option value="STUDENT">Student</option>
          </select>
          <button
            type="button"
            onClick={() => load(1)}
            className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Search
          </button>
        </div>

        {loading ? (
          <LoadingSkeleton rows={5} />
        ) : error ? (
          <ErrorState message={error} onRetry={() => load(page)} />
        ) : users.length === 0 ? (
          <EmptyState icon={Users} title="No users found" description="Try adjusting your search or role filters." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-3 pr-4">User</th>
                  <th className="py-3 pr-4">Role</th>
                  <th className="py-3 pr-4">Enrollment</th>
                  <th className="py-3 pr-4">Department</th>
                  <th className="py-3 pr-4">Status</th>
                  <th className="py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50/70">
                    <td className="py-3 pr-4">
                      <p className="font-semibold text-slate-900">{u.full_name}</p>
                      <p className="text-xs text-slate-500">{u.email}</p>
                    </td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={u.role} />
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs text-slate-600">{u.enrollment_number || '—'}</td>
                    <td className="py-3 pr-4 text-xs text-slate-600">{u.department || '—'}</td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={u.is_active ? 'ACTIVE' : 'REVOKED'} label={u.is_active ? 'Active' : 'Inactive'} />
                    </td>
                    <td className="py-3 text-right">
                      {u.id !== currentUser?.id && (
                        <button
                          type="button"
                          onClick={() => setConfirmUser(u)}
                          className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-semibold ${
                            u.is_active
                              ? 'border-rose-200 text-rose-700 hover:bg-rose-50'
                              : 'border-emerald-200 text-emerald-700 hover:bg-emerald-50'
                          }`}
                        >
                          <Power className="h-3.5 w-3.5" />
                          {u.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <PaginationControls page={page} totalCount={count} onPageChange={setPage} />
      </Card>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create User Account">
        <form onSubmit={form.handleSubmit(handleCreate)} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">First Name</label>
              <input {...form.register('first_name')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Last Name</label>
              <input {...form.register('last_name')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
            <input type="email" {...form.register('email')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Role</label>
              <select {...form.register('role')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white">
                <option value="STUDENT">Student</option>
                <option value="MENTOR">Mentor</option>
                <option value="COORDINATOR">Coordinator</option>
                <option value="ADMIN">Admin</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Department</label>
              <input {...form.register('department')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          {selectedRole === 'STUDENT' && (
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Enrollment Number</label>
              <input {...form.register('enrollment_number')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          )}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Initial Password</label>
            <input type="password" {...form.register('password')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button type="submit" className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">
              Create User
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(confirmUser)}
        onClose={() => setConfirmUser(null)}
        onConfirm={handleToggleActive}
        loading={toggling}
        danger={confirmUser?.is_active}
        title={confirmUser?.is_active ? 'Deactivate Account' : 'Activate Account'}
        message={`Are you sure you want to ${confirmUser?.is_active ? 'deactivate' : 'activate'} ${confirmUser?.full_name} (${confirmUser?.email})?`}
        confirmLabel={confirmUser?.is_active ? 'Deactivate' : 'Activate'}
      />
    </div>
  );
}
