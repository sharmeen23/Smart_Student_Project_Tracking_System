import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Plus, Scale, Sparkles, Trash2 } from 'lucide-react';
import { cyclesApi, evaluationsApi } from '../../api/services';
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
} from '../../components/ui';

const criteriaSchema = z.object({
  cycle: z.coerce.number().min(1),
  category: z.enum(['TEAM', 'INDIVIDUAL']),
  name: z.string().min(2, 'Name is required'),
  description: z.string().optional(),
  max_marks: z.coerce.number().positive('Must be > 0'),
  display_order: z.coerce.number().min(1),
});

export default function CoordinatorCriteriaPage() {
  const toast = useToast();
  const [cycles, setCycles] = useState([]);
  const [selectedCycle, setSelectedCycle] = useState('');
  const [criteria, setCriteria] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);

  const form = useForm({
    resolver: zodResolver(criteriaSchema),
    defaultValues: { category: 'TEAM', max_marks: 10, display_order: 1 },
  });

  const loadCycles = async () => {
    try {
      const res = await cyclesApi.list({ page_size: 50 });
      const list = res.data.results || [];
      setCycles(list);
      if (list.length > 0 && !selectedCycle) {
        setSelectedCycle(String(list[0].id));
      } else {
        setLoading(false);
      }
    } catch (err) {
      setError(getErrorMessage(err));
      setLoading(false);
    }
  };

  const loadCriteria = async (cycleId) => {
    if (!cycleId) return;
    setLoading(true);
    setError('');
    try {
      const res = await evaluationsApi.listCriteria({ cycle: cycleId, page_size: 100 });
      setCriteria(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCycles();
  }, []);

  useEffect(() => {
    if (selectedCycle) loadCriteria(selectedCycle);
  }, [selectedCycle]);

  const handleSeedDefaults = async () => {
    if (!selectedCycle) return;
    try {
      const res = await evaluationsApi.seedDefaultCriteria(Number(selectedCycle));
      toast.success(
        res.data.created_count > 0
          ? `Added ${res.data.created_count} standard criteria (60 Team / 40 Individual).`
          : 'Default rubric criteria already exist for this cycle.'
      );
      loadCriteria(selectedCycle);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const onCreate = async (values) => {
    try {
      await evaluationsApi.createCriteria(values);
      toast.success('Criterion added.');
      setModalOpen(false);
      form.reset({ cycle: selectedCycle, category: 'TEAM', max_marks: 10, display_order: 1 });
      loadCriteria(selectedCycle);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const handleDelete = async (id) => {
    try {
      await evaluationsApi.deleteCriteria(id);
      toast.success('Criterion removed.');
      loadCriteria(selectedCycle);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const teamCriteria = criteria.filter((c) => c.category === 'TEAM');
  const indivCriteria = criteria.filter((c) => c.category === 'INDIVIDUAL');
  const teamTotal = teamCriteria.reduce((acc, c) => acc + Number(c.max_marks), 0);
  const indivTotal = indivCriteria.reduce((acc, c) => acc + Number(c.max_marks), 0);

  return (
    <div>
      <PageHeader
        title="Evaluation Criteria"
        subtitle="Define Team and Individual grading rubrics per project cycle."
        actions={
          selectedCycle && (
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleSeedDefaults}
                className="inline-flex items-center gap-1.5 rounded-xl border border-blue-200 bg-blue-50 px-3.5 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100"
              >
                <Sparkles className="h-4 w-4" /> Load Standard Rubric (60 / 40)
              </button>
              <button
                type="button"
                onClick={() => {
                  form.reset({ cycle: Number(selectedCycle), category: 'TEAM', max_marks: 10, display_order: 1 });
                  setModalOpen(true);
                }}
                className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                <Plus className="h-4 w-4" /> Add Criterion
              </button>
            </div>
          )
        }
      />

      <div className="mb-4">
        <select
          value={selectedCycle}
          onChange={(e) => setSelectedCycle(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
        >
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
        <ErrorState message={error} onRetry={() => loadCriteria(selectedCycle)} />
      ) : criteria.length === 0 ? (
        <EmptyState
          icon={Scale}
          title="No evaluation criteria configured"
          description="Click 'Load Standard Rubric (60 / 40)' or add custom criteria."
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card title={`Team Evaluation Rubric (${teamTotal} marks)`} subtitle="Applied uniformly to the team">
            <div className="space-y-2.5">
              {teamCriteria.map((c) => (
                <div key={c.id} className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-2.5">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{c.name}</p>
                    {c.description && <p className="text-xs text-slate-500">{c.description}</p>}
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status="SUBMITTED" label={`${c.max_marks} pts`} />
                    <button
                      type="button"
                      onClick={() => handleDelete(c.id)}
                      className="text-slate-400 hover:text-rose-600"
                      title="Delete criterion"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card title={`Individual Evaluation Rubric (${indivTotal} marks)`} subtitle="Graded per student separately">
            <div className="space-y-2.5">
              {indivCriteria.map((c) => (
                <div key={c.id} className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-2.5">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{c.name}</p>
                    {c.description && <p className="text-xs text-slate-500">{c.description}</p>}
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status="APPROVED" label={`${c.max_marks} pts`} />
                    <button
                      type="button"
                      onClick={() => handleDelete(c.id)}
                      className="text-slate-400 hover:text-rose-600"
                      title="Delete criterion"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add Evaluation Criterion">
        <form onSubmit={form.handleSubmit(onCreate)} className="space-y-4">
          <input type="hidden" {...form.register('cycle')} />
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
              <select {...form.register('category')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white">
                <option value="TEAM">Team Evaluation</option>
                <option value="INDIVIDUAL">Individual Evaluation</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Max Marks</label>
              <input type="number" step="0.5" {...form.register('max_marks')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Criterion Name</label>
            <input {...form.register('name')} placeholder="e.g. Functionality" className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Description</label>
            <textarea rows={2} {...form.register('description')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Display Order</label>
            <input type="number" min={1} {...form.register('display_order')} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setModalOpen(false)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button type="submit" className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
              Save Criterion
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
