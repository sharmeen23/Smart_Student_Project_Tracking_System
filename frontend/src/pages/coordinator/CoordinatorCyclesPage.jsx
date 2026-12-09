import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { CalendarClock, Edit3, Plus, Power } from 'lucide-react';
import { cyclesApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  Modal,
  PageHeader,
  StatusBadge,
  formatDateTime,
} from '../../components/ui';

const cycleSchema = z
  .object({
    name: z.string().min(2, 'Cycle name is required'),
    academic_year: z.string().min(4, 'Academic year is required'),
    semester: z.string().min(1, 'Semester is required'),
    description: z.string().optional(),
    registration_start: z.string().min(1, 'Start date required'),
    registration_end: z.string().min(1, 'End date required'),
    min_team_size: z.coerce.number().min(1),
    max_team_size: z.coerce.number().min(1),
  })
  .refine((d) => d.max_team_size >= d.min_team_size, {
    message: 'Max team size must be >= Min team size',
    path: ['max_team_size'],
  });

function toLocalInput(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export default function CoordinatorCyclesPage() {
  const toast = useToast();
  const [cycles, setCycles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);

  const form = useForm({
    resolver: zodResolver(cycleSchema),
    defaultValues: { min_team_size: 2, max_team_size: 4 },
  });

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await cyclesApi.list({ page_size: 50 });
      setCycles(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openCreate = () => {
    setEditing(null);
    const now = new Date();
    const nextMonth = new Date(now.getTime() + 21 * 86400000);
    form.reset({
      name: '',
      academic_year: '2026-2027',
      semester: 'Spring',
      description: '',
      registration_start: toLocalInput(now.toISOString()),
      registration_end: toLocalInput(nextMonth.toISOString()),
      min_team_size: 2,
      max_team_size: 4,
    });
    setModalOpen(true);
  };

  const openEdit = (cycle) => {
    setEditing(cycle);
    form.reset({
      name: cycle.name,
      academic_year: cycle.academic_year,
      semester: cycle.semester,
      description: cycle.description || '',
      registration_start: toLocalInput(cycle.registration_start),
      registration_end: toLocalInput(cycle.registration_end),
      min_team_size: cycle.min_team_size,
      max_team_size: cycle.max_team_size,
    });
    setModalOpen(true);
  };

  const onSubmit = async (values) => {
    const payload = {
      ...values,
      registration_start: new Date(values.registration_start).toISOString(),
      registration_end: new Date(values.registration_end).toISOString(),
    };
    try {
      if (editing) {
        await cyclesApi.update(editing.id, payload);
        toast.success('Project cycle updated.');
      } else {
        await cyclesApi.create(payload);
        toast.success('Project cycle created.');
      }
      setModalOpen(false);
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const handleToggle = async (id) => {
    try {
      await cyclesApi.toggleActive(id);
      toast.success('Cycle status updated.');
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Project Cycles"
        subtitle="Configure academic project cycles, registration windows, and custom team size limits."
        actions={
          <button
            type="button"
            onClick={openCreate}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" /> New Project Cycle
          </button>
        }
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : cycles.length === 0 ? (
        <EmptyState
          icon={CalendarClock}
          title="No project cycles yet"
          description="Create your first academic project cycle to allow student teams to register."
          action={
            <button
              type="button"
              onClick={openCreate}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white"
            >
              Create Cycle
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {cycles.map((c) => (
            <Card key={c.id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="text-base font-bold text-slate-900">{c.name}</h3>
                  <p className="text-xs text-slate-500">
                    {c.academic_year} • {c.semester}
                  </p>
                </div>
                <div className="flex items-center gap-1.5">
                  <StatusBadge status={c.is_active ? 'ACTIVE' : 'REVOKED'} label={c.is_active ? 'Active' : 'Inactive'} />
                  {c.is_registration_open && <StatusBadge status="SUBMITTED" label="Reg Open" />}
                </div>
              </div>
              {c.description && <p className="mt-3 text-xs text-slate-600">{c.description}</p>}
              <div className="mt-4 grid grid-cols-2 gap-2 rounded-xl bg-slate-50 p-3 text-xs">
                <div>
                  <span className="text-slate-400">Start:</span>
                  <p className="font-medium text-slate-800">{formatDateTime(c.registration_start)}</p>
                </div>
                <div>
                  <span className="text-slate-400">End:</span>
                  <p className="font-medium text-slate-800">{formatDateTime(c.registration_end)}</p>
                </div>
                <div className="col-span-2 pt-1 border-t border-slate-200/70">
                  <span className="text-slate-500">Team Size Rule: </span>
                  <span className="font-semibold text-blue-700">
                    {c.min_team_size} – {c.max_team_size} members
                  </span>
                </div>
              </div>
              <div className="mt-4 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => openEdit(c)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Edit3 className="h-3.5 w-3.5" /> Edit
                </button>
                <button
                  type="button"
                  onClick={() => handleToggle(c.id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-blue-200 px-3 py-1.5 text-xs font-semibold text-blue-700 hover:bg-blue-50"
                >
                  <Power className="h-3.5 w-3.5" /> {c.is_active ? 'Deactivate' : 'Activate'}
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? 'Edit Project Cycle' : 'Create Project Cycle'}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Cycle Name</label>
            <input {...form.register('name')} placeholder="e.g. Capstone Spring 2027" className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            {form.formState.errors.name && <p className="mt-1 text-xs text-rose-600">{form.formState.errors.name.message}</p>}
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Academic Year</label>
              <input {...form.register('academic_year')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Semester</label>
              <input {...form.register('semester')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Registration Start</label>
              <input type="datetime-local" {...form.register('registration_start')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Registration End</label>
              <input type="datetime-local" {...form.register('registration_end')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Min Team Size</label>
              <input type="number" min={1} {...form.register('min_team_size')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Max Team Size</label>
              <input type="number" min={1} {...form.register('max_team_size')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
              {form.formState.errors.max_team_size && (
                <p className="mt-1 text-xs text-rose-600">{form.formState.errors.max_team_size.message}</p>
              )}
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Description</label>
            <textarea rows={3} {...form.register('description')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button type="submit" disabled={form.formState.isSubmitting} className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">
              {editing ? 'Save Changes' : 'Create Cycle'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
