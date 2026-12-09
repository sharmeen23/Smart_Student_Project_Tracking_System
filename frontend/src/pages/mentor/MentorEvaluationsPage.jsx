import { useEffect, useState } from 'react';
import { Award, History } from 'lucide-react';
import { evaluationsApi, milestonesApi, teamsApi } from '../../api/services';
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

export default function MentorEvaluationsPage() {
  const toast = useToast();
  const [teams, setTeams] = useState([]);
  const [selectedTeamId, setSelectedTeamId] = useState('');
  const [evalType, setEvalType] = useState('TEAM');
  const [selectedStudentId, setSelectedStudentId] = useState('');
  const [selectedMilestoneId, setSelectedMilestoneId] = useState('');

  const [criteria, setCriteria] = useState([]);
  const [milestones, setMilestones] = useState([]);
  const [evaluations, setEvaluations] = useState([]);
  const [scoresMap, setScoresMap] = useState({});
  const [comments, setComments] = useState('');
  const [isPublished, setIsPublished] = useState(true);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [historyEval, setHistoryEval] = useState(null);

  const loadTeams = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await teamsApi.list({ is_active: true, page_size: 50 });
      const list = res.data.results || [];
      setTeams(list);
      if (list.length > 0 && !selectedTeamId) {
        setSelectedTeamId(String(list[0].id));
      } else {
        setLoading(false);
      }
    } catch (err) {
      setError(getErrorMessage(err));
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTeams();
  }, []);

  const currentTeam = teams.find((t) => String(t.id) === selectedTeamId);

  const loadTeamEvalContext = async (team) => {
    if (!team) return;
    setLoading(true);
    try {
      const [cRes, mRes, eRes] = await Promise.all([
        evaluationsApi.listCriteria({ cycle: team.cycle, page_size: 100 }),
        milestonesApi.list({ cycle: team.cycle, page_size: 100 }),
        evaluationsApi.list({ team: team.id, page_size: 50 }),
      ]);
      setCriteria(cRes.data.results || []);
      setMilestones(mRes.data.results || []);
      setEvaluations(eRes.data.results || []);
      if (team.active_members?.length > 0) {
        setSelectedStudentId(String(team.active_members[0].student.id));
      }
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (currentTeam) loadTeamEvalContext(currentTeam);
  }, [selectedTeamId]);

  const activeCriteria = criteria.filter((c) => c.category === evalType);

  useEffect(() => {
    const init = {};
    activeCriteria.forEach((c) => {
      init[c.id] = { marks_awarded: '', remarks: '' };
    });
    setScoresMap(init);
  }, [evalType, criteria]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!currentTeam) return;
    if (activeCriteria.length === 0) {
      toast.error('Coordinator has not configured criteria for this category yet.');
      return;
    }
    const scores = activeCriteria.map((c) => ({
      criteria: c.id,
      marks_awarded: scoresMap[c.id]?.marks_awarded === '' ? '0' : String(scoresMap[c.id]?.marks_awarded),
      remarks: scoresMap[c.id]?.remarks || '',
    }));

    setSaving(true);
    try {
      await evaluationsApi.submit({
        team: currentTeam.id,
        milestone: selectedMilestoneId ? Number(selectedMilestoneId) : null,
        evaluation_type: evalType,
        student: evalType === 'INDIVIDUAL' ? Number(selectedStudentId) : null,
        comments,
        is_published: isPublished,
        scores,
      });
      toast.success('Evaluation recorded successfully.');
      setComments('');
      loadTeamEvalContext(currentTeam);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const totalPreview = activeCriteria.reduce(
    (sum, c) => sum + (parseFloat(scoresMap[c.id]?.marks_awarded || '0') || 0),
    0
  );
  const maxPreview = activeCriteria.reduce((sum, c) => sum + parseFloat(c.max_marks), 0);

  if (loading && teams.length === 0) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={error} onRetry={loadTeams} />;
  if (teams.length === 0) {
    return <EmptyState icon={Award} title="No assigned teams" description="Assigned teams will appear here for evaluation." />;
  }

  return (
    <div>
      <PageHeader
        title="Team & Individual Evaluations"
        subtitle="Score assigned teams and individual students using Coordinator-defined rubrics."
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2" title="Submit / Update Evaluation">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Team</label>
                <select
                  value={selectedTeamId}
                  onChange={(e) => setSelectedTeamId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                >
                  {teams.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name} — {t.project_title}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Evaluation Type</label>
                <select
                  value={evalType}
                  onChange={(e) => setEvalType(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                >
                  <option value="TEAM">Team Evaluation</option>
                  <option value="INDIVIDUAL">Individual Student Evaluation</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {evalType === 'INDIVIDUAL' && (
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Student</label>
                  <select
                    value={selectedStudentId}
                    onChange={(e) => setSelectedStudentId(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                  >
                    {currentTeam?.active_members?.map((m) => (
                      <option key={m.student.id} value={m.student.id}>
                        {m.student.full_name} ({m.student.enrollment_number})
                      </option>
                    ))}
                  </select>
                </div>
              )}
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Milestone (Optional)</label>
                <select
                  value={selectedMilestoneId}
                  onChange={(e) => setSelectedMilestoneId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                >
                  <option value="">General / Final Evaluation</option>
                  {milestones.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.title}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {activeCriteria.length === 0 ? (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-800">
                No {evalType.toLowerCase()} criteria defined for this project cycle yet. Ask the Coordinator to configure evaluation criteria.
              </div>
            ) : (
              <div className="space-y-3">
                {activeCriteria.map((c) => (
                  <div key={c.id} className="rounded-xl border border-slate-200 p-3 grid grid-cols-1 sm:grid-cols-12 gap-3 items-center">
                    <div className="sm:col-span-5">
                      <p className="text-xs font-bold text-slate-900">{c.name}</p>
                      <p className="text-[11px] text-slate-500">Max: {c.max_marks} marks</p>
                    </div>
                    <div className="sm:col-span-3">
                      <input
                        type="number"
                        step="0.5"
                        min={0}
                        max={c.max_marks}
                        required
                        placeholder={`0 - ${c.max_marks}`}
                        value={scoresMap[c.id]?.marks_awarded ?? ''}
                        onChange={(e) =>
                          setScoresMap((prev) => ({
                            ...prev,
                            [c.id]: { ...prev[c.id], marks_awarded: e.target.value },
                          }))
                        }
                        className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 text-sm"
                      />
                    </div>
                    <div className="sm:col-span-4">
                      <input
                        type="text"
                        placeholder="Remarks (optional)"
                        value={scoresMap[c.id]?.remarks ?? ''}
                        onChange={(e) =>
                          setScoresMap((prev) => ({
                            ...prev,
                            [c.id]: { ...prev[c.id], remarks: e.target.value },
                          }))
                        }
                        className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs"
                      />
                    </div>
                  </div>
                ))}

                <div className="flex items-center justify-between rounded-xl bg-blue-50 px-4 py-2.5 text-sm font-bold text-blue-900">
                  <span>Computed Total</span>
                  <span>
                    {totalPreview.toFixed(2)} / {maxPreview.toFixed(2)}
                  </span>
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Overall Comments</label>
              <textarea
                rows={2}
                value={comments}
                onChange={(e) => setComments(e.target.value)}
                placeholder="Strengths, improvements, viva notes..."
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>

            <div className="flex items-center justify-between pt-2">
              <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
                <input type="checkbox" checked={isPublished} onChange={(e) => setIsPublished(e.target.checked)} />
                Publish marks immediately to student(s)
              </label>
              <button
                type="submit"
                disabled={saving || activeCriteria.length === 0}
                className="rounded-xl bg-blue-600 px-5 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {saving ? 'Saving...' : 'Save Evaluation'}
              </button>
            </div>
          </form>
        </Card>

        <Card title="Recorded Evaluations" subtitle="Click history to inspect past revisions">
          {evaluations.length === 0 ? (
            <p className="py-8 text-center text-xs text-slate-400">No evaluations submitted for this team yet.</p>
          ) : (
            <div className="space-y-3">
              {evaluations.map((ev) => (
                <div key={ev.id} className="rounded-xl border border-slate-200 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <StatusBadge status={ev.evaluation_type === 'TEAM' ? 'SUBMITTED' : 'APPROVED'} label={ev.evaluation_type} />
                    <span className="font-bold text-slate-900">
                      {ev.total_marks} / {ev.max_total_marks}
                    </span>
                  </div>
                  <p className="font-semibold text-slate-800">
                    {ev.student_detail ? ev.student_detail.full_name : ev.team_name}
                  </p>
                  <p className="text-slate-500">
                    v{ev.version} • {ev.is_published ? 'Published' : 'Draft'} • {formatDateTime(ev.updated_at)}
                  </p>
                  <button
                    type="button"
                    onClick={() => setHistoryEval(ev)}
                    className="inline-flex items-center gap-1 text-blue-600 font-semibold hover:underline pt-1"
                  >
                    <History className="h-3.5 w-3.5" /> View History ({ev.history?.length || 0})
                  </button>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Modal open={Boolean(historyEval)} onClose={() => setHistoryEval(null)} title="Evaluation Revision History">
        {historyEval && (
          <div className="space-y-3">
            {historyEval.history?.map((h) => (
              <div key={h.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-1.5">
                <div className="flex justify-between font-semibold text-slate-900">
                  <span>Version {h.version}</span>
                  <span>
                    {h.total_marks} / {h.max_total_marks}
                  </span>
                </div>
                <p className="text-slate-500">{formatDateTime(h.recorded_at)} by {h.evaluator_name}</p>
                {h.comments && <p className="text-slate-700">{h.comments}</p>}
                <div className="grid grid-cols-2 gap-1 pt-1">
                  {h.scores_snapshot?.map((s, idx) => (
                    <div key={idx} className="rounded bg-white px-2 py-1 border border-slate-100">
                      {s.criteria_name}: <span className="font-semibold">{s.marks_awarded}/{s.max_marks}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  );
}
