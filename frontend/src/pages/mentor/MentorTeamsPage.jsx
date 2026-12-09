import { useEffect, useState } from 'react';
import { Eye, Users } from 'lucide-react';
import { milestonesApi, projectsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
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

export default function MentorTeamsPage() {
  const [projects, setProjects] = useState([]);
  const [milestones, setMilestones] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(null);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [pRes, mRes] = await Promise.all([
        projectsApi.list({ page_size: 50 }),
        milestonesApi.list({ page_size: 100 }),
      ]);
      setProjects(pRes.data.results || []);
      setMilestones(mRes.data.results || []);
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
        title="Assigned Teams & Projects"
        subtitle="Inspect your assigned teams, student members, project proposals, and cycle milestones."
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : projects.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No assigned teams yet"
          description="Once the Coordinator assigns teams to you, they will appear here."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {projects.map((p) => (
            <Card key={p.id}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-xs font-bold text-blue-600">{p.team?.name}</span>
                  <h3 className="text-base font-bold text-slate-900">{p.title}</h3>
                  <p className="text-xs text-slate-500">
                    {p.cycle_name} • {p.domain}
                  </p>
                </div>
                <StatusBadge status={p.status} />
              </div>
              <p className="mt-3 text-xs text-slate-600 line-clamp-2">{p.abstract}</p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {p.team?.active_members?.map((m) => (
                  <span key={m.id} className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-medium">
                    {m.student.full_name} ({m.student.enrollment_number})
                  </span>
                ))}
              </div>
              <div className="mt-4 flex justify-end">
                <button
                  type="button"
                  onClick={() => setSelected(p)}
                  className="inline-flex items-center gap-1 rounded-xl border border-blue-200 px-3 py-1.5 text-xs font-semibold text-blue-700 hover:bg-blue-50"
                >
                  <Eye className="h-3.5 w-3.5" /> View Details & Milestones
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title={selected?.title || 'Project Details'} maxWidth="max-w-2xl">
        {selected && (
          <div className="space-y-4 text-xs">
            <div className="rounded-xl bg-slate-50 p-3 flex flex-wrap justify-between gap-2">
              <span className="font-semibold text-slate-800">
                {selected.team?.name} • {selected.cycle_name}
              </span>
              <span className="text-slate-600">Tech Stack: {selected.tech_stack}</span>
            </div>
            <div>
              <p className="font-semibold text-slate-800">Problem Statement</p>
              <p className="mt-1 text-slate-600 whitespace-pre-line">{selected.problem_statement}</p>
            </div>
            <div>
              <p className="font-semibold text-slate-800">Abstract</p>
              <p className="mt-1 text-slate-600 whitespace-pre-line">{selected.abstract}</p>
            </div>
            <div>
              <p className="font-semibold text-slate-800">Proposed Solution</p>
              <p className="mt-1 text-slate-600 whitespace-pre-line">{selected.proposed_solution}</p>
            </div>
            <div>
              <p className="font-semibold text-slate-800 mb-2">Cycle Milestones</p>
              <div className="space-y-2">
                {milestones
                  .filter((m) => m.cycle === selected.cycle && (!m.team || m.team === selected.team?.id))
                  .map((m) => (
                    <div key={m.id} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
                      <span className="font-medium text-slate-800">{m.title}</span>
                      <span className="text-blue-600 font-semibold">{formatDateTime(m.due_date)}</span>
                    </div>
                  ))}
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
