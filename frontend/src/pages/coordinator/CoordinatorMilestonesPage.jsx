import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { BookOpen, Plus, Trash2 } from 'lucide-react';
import { cyclesApi, milestonesApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import {
  Card,
  ConfirmDialog,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  Modal,
  PageHeader,
  StatusBadge,
  formatDateTime,
} from '../../components/ui';

const milestoneSchema = z.object({
  cycle: z.coerce.number().min(1, 'Select a cycle'),
  title: z.string().min(2, 'Title is required'),
  description: z.string().optional(),
  due_date: z.string().min(1, 'Due date required'),
  weightage: z.coerce.number().min(0).max(100),
  order: z.coerce.number().min(1),
  is_mandatory: z.boolean().default(true),
});

export default function CoordinatorMilestonesPage() {
  const toast = useToast();
  const [milestones, setMilestones] = useState([]);
  const [cycles, setCycles] = useState([]);
  const [cycleFilter, setCycleFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);

  const form = useForm({
    resolver: zodResolver(milestoneSchema),
    defaultValues: { weightage: 20, order: 1, is_mandatory: true },
  });

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [mRes, cRes] = await Promise.all([
        milestonesApi.list({ ...(cycleFilter ? { cycle: cycleFilter } : {}), page_size: 100 }),
        cyclesApi.list({ page_size: 50 }),
      ]);
      setMilestones(mRes.data.results || []);
      setCycles(cRes.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [cycleFilter]);

  const onCreate = async (values) => {
    try {
      await milestonesApi.create({
        ...values,
        due_date: new Date(values.due_date).toISOString(),
      });
      toast.success('Milestone created and participants notified.');
      setModalOpen(false);
      form.reset({ weightage: 20, order: 1, is_mandatory: true });
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await milestonesApi.remove(deleteTarget.id);
      toast.success('Milestone deleted.');
      setDeleteTarget(null);
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Milestones & Deadlines"
        subtitle="Create academic project deliverables and submission deadlines."
        actions={
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" /> Add Milestone
          </button>
        }
      />

      <Card>
        <div className="mb-4 flex items-center justify-between gap-3">
          <select
            value={cycleFilter}
            onChange={(e) => setCycleFilter(e.target.value)}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white"
          >
            <option value="">All Cycles</option>
            {cycles.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>

        {loading ? (
          <LoadingSkeleton rows={4} />
        ) : error ? (
          <ErrorState message={error} onRetry={load} />
        ) : milestones.length === 0 ? (
          <EmptyState icon={BookOpen} title="No milestones defined" description="Add milestones for teams to submit deliverables." />
        ) : (
          <div className="space-y-3">
            {milestones.map((m) => (
              <div
                key={m.id}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border border-slate-200/80 p-4 hover:bg-slate-50/60"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-md bg-blue-50 px-2 py-0.5 text-xs font-bold text-blue-700">
                      #{m.order}
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">{m.title}</h3>
                    <StatusBadge status={m.is_overdue ? 'EXPIRED' : 'ACTIVE'} label={m.is_overdue ? 'Past Due' : 'Upcoming'} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Cycle: {m.cycle_name} • Due: {formatDateTime(m.due_date)} • Weightage: {m.weightage}%
                  </p>
                  {m.description && <p className="mt-1.5 text-xs text-slate-600">{m.description}</p>}
                </div>
                <button
                  type="button"
                  onClick={() => setDeleteTarget(m)}
                  className="inline-flex items-center gap-1 self-start rounded-lg border border-rose-200 px-2.5 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                >
                  <Trash2 className="h-3.5 w-3.5" /> Delete
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Create Milestone">
        <form onSubmit={form.handleSubmit(onCreate)} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Project Cycle</label>
            <select {...form.register('cycle')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white">
              <option value="">Select cycle...</option>
              {cycles.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Title</label>
            <input {...form.register('title')} placeholder="e.g. SRS & Architecture Document" className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Description</label>
            <textarea rows={2} {...form.register('description')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="sm:col-span-1">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Order</label>
              <input type="number" min={1} {...form.register('order')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div className="sm:col-span-1">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Weightage (%)</label>
              <input type="number" min={0} max={100} {...form.register('weightage')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div className="sm:col-span-1">
              <label className="block text-xs font-semibold text-slate-700 mb-1">Due Date</label>
              <input type="datetime-local" {...form.register('due_date')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button type="submit" disabled={form.formState.isSubmitting} className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
              Create Milestone
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        danger
        title="Delete Milestone"
        message={`Delete milestone "${deleteTarget?.title}"?`}
        confirmLabel="Delete"
      />
    </div>
  );
}
