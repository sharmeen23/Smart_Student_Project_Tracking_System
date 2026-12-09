import { useEffect, useState } from 'react';
import { Award } from 'lucide-react';
import { evaluationsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  PageHeader,
  StatusBadge,
  formatDateTime,
} from '../../components/ui';

export default function StudentMarksPage() {
  const [evals, setEvals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await evaluationsApi.list({ page_size: 50 });
      setEvals(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const teamEvals = evals.filter((e) => e.evaluation_type === 'TEAM');
  const indivEvals = evals.filter((e) => e.evaluation_type === 'INDIVIDUAL');

  return (
    <div>
      <PageHeader
        title="Marks & Evaluations"
        subtitle="View published Team and Individual assessment marks and criterion feedback."
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : evals.length === 0 ? (
        <EmptyState
          icon={Award}
          title="No published marks yet"
          description="Your Mentor's published team and individual evaluation scores will appear here."
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card title="Team Evaluations" subtitle="Shared marks awarded to your project team">
            {teamEvals.length === 0 ? (
              <p className="text-xs text-slate-400">No published team evaluations yet.</p>
            ) : (
              <div className="space-y-4">
                {teamEvals.map((ev) => (
                  <div key={ev.id} className="rounded-xl border border-slate-200 p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-bold text-slate-900">{ev.project_title}</p>
                        <p className="text-xs text-slate-500">
                          Evaluated by {ev.evaluator_name} • {formatDateTime(ev.updated_at)}
                        </p>
                      </div>
                      <StatusBadge status="APPROVED" label={`${ev.total_marks} / ${ev.max_total_marks}`} />
                    </div>

                    <div className="space-y-1.5">
                      {ev.scores.map((s) => (
                        <div key={s.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-1.5 text-xs">
                          <div>
                            <span className="font-medium text-slate-800">{s.criteria_name}</span>
                            {s.remarks && <p className="text-[11px] text-slate-500">{s.remarks}</p>}
                          </div>
                          <span className="font-bold text-blue-700">
                            {s.marks_awarded} / {s.max_marks}
                          </span>
                        </div>
                      ))}
                    </div>

                    {ev.comments && (
                      <p className="rounded-lg bg-blue-50/70 px-3 py-2 text-xs text-blue-900">
                        <span className="font-semibold">Mentor Comments: </span>
                        {ev.comments}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card title="Individual Evaluations" subtitle="Personal marks awarded to you by your Mentor">
            {indivEvals.length === 0 ? (
              <p className="text-xs text-slate-400">No published individual evaluations yet.</p>
            ) : (
              <div className="space-y-4">
                {indivEvals.map((ev) => (
                  <div key={ev.id} className="rounded-xl border border-slate-200 p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-bold text-slate-900">{ev.milestone_title || 'Final Individual Assessment'}</p>
                        <p className="text-xs text-slate-500">
                          Evaluated by {ev.evaluator_name} • {formatDateTime(ev.updated_at)}
                        </p>
                      </div>
                      <StatusBadge status="SUBMITTED" label={`${ev.total_marks} / ${ev.max_total_marks}`} />
                    </div>

                    <div className="space-y-1.5">
                      {ev.scores.map((s) => (
                        <div key={s.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-1.5 text-xs">
                          <div>
                            <span className="font-medium text-slate-800">{s.criteria_name}</span>
                            {s.remarks && <p className="text-[11px] text-slate-500">{s.remarks}</p>}
                          </div>
                          <span className="font-bold text-emerald-700">
                            {s.marks_awarded} / {s.max_marks}
                          </span>
                        </div>
                      ))}
                    </div>

                    {ev.comments && (
                      <p className="rounded-lg bg-emerald-50/70 px-3 py-2 text-xs text-emerald-900">
                        <span className="font-semibold">Mentor Comments: </span>
                        {ev.comments}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
