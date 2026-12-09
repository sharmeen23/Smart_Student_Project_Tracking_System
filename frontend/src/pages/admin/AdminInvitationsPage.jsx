import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Copy, MailPlus, RefreshCw, Ban } from 'lucide-react';
import { accountsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  Modal,
  PageHeader,
  PaginationControls,
  StatusBadge,
  formatDateTime,
} from '../../components/ui';

const inviteSchema = z.object({
  email: z.string().email('Valid email required'),
  first_name: z.string().min(1, 'First name required'),
  last_name: z.string().min(1, 'Last name required'),
  role: z.enum(['COORDINATOR', 'MENTOR', 'STUDENT', 'ADMIN']),
  enrollment_number: z.string().optional(),
  department: z.string().optional(),
});

export default function AdminInvitationsPage() {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [generatedLink, setGeneratedLink] = useState('');

  const form = useForm({
    resolver: zodResolver(inviteSchema),
    defaultValues: { role: 'STUDENT' },
  });
  const role = form.watch('role');

  const load = async (targetPage = page) => {
    setLoading(true);
    setError('');
    try {
      const params = { page: targetPage };
      if (statusFilter) params.status = statusFilter;
      const res = await accountsApi.listInvitations(params);
      setItems(res.data.results || []);
      setCount(res.data.count || 0);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(page);
  }, [page, statusFilter]);

  const onCreate = async (values) => {
    try {
      const res = await accountsApi.createInvitation({
        ...values,
        enrollment_number: values.role === 'STUDENT' ? values.enrollment_number : null,
      });
      setGeneratedLink(res.data.invite_url);
      toast.success('Single-use invitation created.');
      form.reset({ role: 'STUDENT' });
      setModalOpen(false);
      load(1);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const handleResend = async (id) => {
    try {
      const res = await accountsApi.resendInvitation(id);
      setGeneratedLink(res.data.invite_url);
      toast.success('Fresh invitation link generated.');
      load(page);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const handleRevoke = async (id) => {
    try {
      await accountsApi.revokeInvitation(id);
      toast.success('Invitation revoked.');
      load(page);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const copyLink = async () => {
    if (!generatedLink) return;
    try {
      await navigator.clipboard.writeText(generatedLink);
      toast.success('Invitation URL copied to clipboard.');
    } catch {
      toast.info('Copy the URL manually from the box.');
    }
  };

  return (
    <div>
      <PageHeader
        title="User Invitations"
        subtitle="Generate secure, expiring, single-use onboarding links for Coordinators, Mentors, and Students."
        actions={
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <MailPlus className="h-4 w-4" /> Send Invitation
          </button>
        }
      />

      {generatedLink && (
        <div className="mb-6 rounded-2xl border border-blue-200 bg-blue-50 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <p className="text-xs font-bold text-blue-900">Active Single-Use Invitation Link</p>
            <p className="mt-1 truncate font-mono text-xs text-blue-700">{generatedLink}</p>
          </div>
          <button
            type="button"
            onClick={copyLink}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <Copy className="h-3.5 w-3.5" /> Copy Link
          </button>
        </div>
      )}

      <Card>
        <div className="mb-4 flex items-center justify-between gap-3">
          <select
            value={statusFilter}
            onChange={(e) => {
              setPage(1);
              setStatusFilter(e.target.value);
            }}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white"
          >
            <option value="">All Statuses</option>
            <option value="PENDING">Pending</option>
            <option value="USED">Used</option>
            <option value="EXPIRED">Expired</option>
            <option value="REVOKED">Revoked</option>
          </select>
        </div>

        {loading ? (
          <LoadingSkeleton rows={5} />
        ) : error ? (
          <ErrorState message={error} onRetry={() => load(page)} />
        ) : items.length === 0 ? (
          <EmptyState
            icon={MailPlus}
            title="No invitations yet"
            description="Invite Coordinators, Mentors, and Students so they can create their passwords."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-3 pr-4">Invitee</th>
                  <th className="py-3 pr-4">Role</th>
                  <th className="py-3 pr-4">Enrollment</th>
                  <th className="py-3 pr-4">Status</th>
                  <th className="py-3 pr-4">Expires</th>
                  <th className="py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((inv) => (
                  <tr key={inv.id} className="hover:bg-slate-50/70">
                    <td className="py-3 pr-4">
                      <p className="font-semibold text-slate-900">
                        {inv.first_name} {inv.last_name}
                      </p>
                      <p className="text-xs text-slate-500">{inv.email}</p>
                    </td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={inv.role} />
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">{inv.enrollment_number || '—'}</td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={inv.status} />
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-500">{formatDateTime(inv.expires_at)}</td>
                    <td className="py-3 text-right space-x-2">
                      {inv.status !== 'USED' && (
                        <>
                          <button
                            type="button"
                            onClick={() => handleResend(inv.id)}
                            className="inline-flex items-center gap-1 rounded-lg border border-blue-200 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-50"
                          >
                            <RefreshCw className="h-3 w-3" /> Resend
                          </button>
                          {inv.status === 'PENDING' && (
                            <button
                              type="button"
                              onClick={() => handleRevoke(inv.id)}
                              className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                            >
                              <Ban className="h-3 w-3" /> Revoke
                            </button>
                          )}
                        </>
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

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Invite User">
        <form onSubmit={form.handleSubmit(onCreate)} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">First Name</label>
              <input {...form.register('first_name')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
              {form.formState.errors.first_name && (
                <p className="mt-1 text-xs text-rose-600">{form.formState.errors.first_name.message}</p>
              )}
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Last Name</label>
              <input {...form.register('last_name')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
              {form.formState.errors.last_name && (
                <p className="mt-1 text-xs text-rose-600">{form.formState.errors.last_name.message}</p>
              )}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Email Address</label>
            <input type="email" {...form.register('email')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            {form.formState.errors.email && (
              <p className="mt-1 text-xs text-rose-600">{form.formState.errors.email.message}</p>
            )}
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
              <input {...form.register('department')} placeholder="e.g. CSE" className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>

          {role === 'STUDENT' && (
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Enrollment Number</label>
              <input {...form.register('enrollment_number')} placeholder="e.g. ENR2026001" className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button
              type="submit"
              disabled={form.formState.isSubmitting}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              {form.formState.isSubmitting ? 'Creating...' : 'Generate Invite Link'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
