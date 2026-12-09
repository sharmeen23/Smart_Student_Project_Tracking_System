import { useEffect, useState } from 'react';
import { CheckCircle2, FolderKanban, History, UserPlus, Users } from 'lucide-react';
import { accountsApi, projectsApi, teamsApi } from '../../api/services';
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

export default function CoordinatorTeamsPage() {
  const toast = useToast();
  const [teams, setTeams] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [selected, setSelected] = useState(null);
  const [logs, setLogs] = useState([]);
  const [reason, setReason] = useState('');
  const [removeIds, setRemoveIds] = useState([]);
  const [addStudent, setAddStudent] = useState(null);
  const [newLeaderId, setNewLeaderId] = useState('');
  const [query, setQuery] = useState('');
  const [studentResults, setStudentResults] = useState([]);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await teamsApi.list({ page_size: 50 });
      setTeams(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openManage = async (team) => {
    setSelected(team);
    setReason('');
    setRemoveIds([]);
    setAddStudent(null);
    setNewLeaderId(String(team.leader?.id || ''));
    setQuery('');
    setStudentResults([]);
    try {
      const res = await teamsApi.getMembershipLogs(team.id);
      setLogs(res.data || []);
    } catch {
      setLogs([]);
    }
  };

  const searchStudents = async (q) => {
    setQuery(q);
    if (!q.trim()) {
      setStudentResults([]);
      return;
    }
    try {
      const res = await accountsApi.searchStudents(q.trim());
      setStudentResults(res.data || []);
    } catch {
      // ignore
    }
  };

  const toggleRemove = (studentId) => {
    setRemoveIds((prev) =>
      prev.includes(studentId) ? prev.filter((id) => id !== studentId) : [...prev, studentId]
    );
  };

  const handleSaveMembers = async () => {
    if (!selected) return;
    if (!reason.trim()) {
      toast.error('Please enter a reason for post-approval membership changes.');
      return;
    }
    setSaving(true);
    try {
      const res = await teamsApi.modifyMembers(selected.id, {
        add_student_ids: addStudent ? [addStudent.id] : [],
        remove_student_ids: removeIds,
        new_leader_id: newLeaderId ? Number(newLeaderId) : null,
        reason: reason.trim(),
      });
      toast.success('Official team membership updated.');
      setSelected(res.data);
      setReason('');
      setRemoveIds([]);
      setAddStudent(null);
      const logRes = await teamsApi.getMembershipLogs(selected.id);
      setLogs(logRes.data || []);
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleMarkCompleted = async (projectId) => {
    try {
      await projectsApi.markCompleted(projectId);
      toast.success('Project marked as completed.');
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Official Teams & Projects"
        subtitle="Manage approved project teams, post-approval membership edits (with audit reasons), and completion."
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : teams.length === 0 ? (
        <EmptyState
          icon={FolderKanban}
          title="No approved teams yet"
          description="Approved project registrations automatically create official teams and projects."
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {teams.map((t) => (
            <Card key={t.id}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-xs font-bold text-blue-600">{t.name}</span>
                  <h3 className="text-base font-bold text-slate-900">{t.project_title}</h3>
                  <p className="text-xs text-slate-500">
                    {t.cycle_name} • {t.project_domain}
                  </p>
                </div>
                <StatusBadge status={t.project_status} />
              </div>

              <div className="mt-3 rounded-xl bg-slate-50 p-3 text-xs space-y-1.5">
                <p>
                  <span className="text-slate-400">Mentor: </span>
                  <span className="font-semibold text-slate-800">
                    {t.active_mentor ? t.active_mentor.mentor.full_name : 'Unassigned'}
                  </span>
                </p>
                <p className="text-slate-400">Active Members ({t.active_members?.length}):</p>
                <div className="flex flex-wrap gap-1.5">
                  {t.active_members?.map((m) => (
                    <span
                      key={m.id}
                      className={`rounded-lg px-2 py-1 text-[11px] font-medium border ${
                        m.is_leader
                          ? 'bg-blue-50 border-blue-200 text-blue-800'
                          : 'bg-white border-slate-200 text-slate-700'
                      }`}
                    >
                      {m.student.full_name} {m.is_leader ? '(Leader)' : ''}
                    </span>
                  ))}
                </div>
              </div>

              <div className="mt-4 flex flex-wrap justify-end gap-2">
                {t.is_active && (
                  <button
                    type="button"
                    onClick={() => openManage(t)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <Users className="h-3.5 w-3.5" /> Edit Members / Logs
                  </button>
                )}
                {t.project_status === 'ACTIVE' && (
                  <button
                    type="button"
                    onClick={() => handleMarkCompleted(t.project_id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Mark Completed
                  </button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title={`Manage Team: ${selected?.name}`} maxWidth="max-w-2xl">
        {selected && (
          <div className="space-y-5">
            <div>
              <p className="text-xs font-semibold text-slate-700 mb-2">
                Active Members (Allowed size: {selected.min_team_size}–{selected.max_team_size})
              </p>
              <div className="space-y-2">
                {selected.active_members.map((m) => (
                  <div key={m.id} className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2 text-xs">
                    <div>
                      <span className="font-semibold text-slate-900">{m.student.full_name}</span>
                      <span className="ml-2 font-mono text-slate-500">{m.student.enrollment_number}</span>
                      {m.is_leader && (
                        <span className="ml-2 rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-bold text-blue-700">
                          LEADER
                        </span>
                      )}
                    </div>
                    <label className="inline-flex items-center gap-1.5 text-rose-600 font-semibold cursor-pointer">
                      <input
                        type="checkbox"
                        checked={removeIds.includes(m.student.id)}
                        onChange={() => toggleRemove(m.student.id)}
                      />
                      Remove
                    </label>
                  </div>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Add Student (optional)</label>
                <input
                  value={query}
                  onChange={(e) => searchStudents(e.target.value)}
                  placeholder="Search enrollment or name..."
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
                />
                {addStudent && (
                  <p className="mt-1 text-xs text-emerald-700 font-semibold">
                    Selected to add: {addStudent.full_name} ({addStudent.enrollment_number})
                  </p>
                )}
                {studentResults.length > 0 && (
                  <div className="mt-1 max-h-28 overflow-y-auto rounded-lg border border-slate-200 divide-y">
                    {studentResults.map((s) => (
                      <button
                        key={s.id}
                        type="button"
                        onClick={() => {
                          setAddStudent(s);
                          setStudentResults([]);
                          setQuery(s.full_name);
                        }}
                        className="flex w-full items-center justify-between px-2.5 py-1.5 text-left text-xs hover:bg-blue-50"
                      >
                        <span>
                          {s.full_name} ({s.enrollment_number})
                        </span>
                        <UserPlus className="h-3.5 w-3.5 text-blue-600" />
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Team Leader</label>
                <select
                  value={newLeaderId}
                  onChange={(e) => setNewLeaderId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs bg-white"
                >
                  {selected.active_members
                    .filter((m) => !removeIds.includes(m.student.id))
                    .map((m) => (
                      <option key={m.student.id} value={m.student.id}>
                        {m.student.full_name}
                      </option>
                    ))}
                  {addStudent && <option value={addStudent.id}>{addStudent.full_name} (New)</option>}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Reason for Official Membership Change (Required)
              </label>
              <textarea
                rows={2}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Document academic reason for this change..."
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
              />
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                disabled={saving}
                onClick={handleSaveMembers}
                className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
              >
                {saving ? 'Updating...' : 'Save Official Membership'}
              </button>
            </div>

            <div className="border-t border-slate-100 pt-4">
              <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                <History className="h-3.5 w-3.5" /> Audit History
              </h4>
              <div className="space-y-2 max-h-40 overflow-y-auto">
                {logs.map((l) => (
                  <div key={l.id} className="rounded-lg bg-slate-50 px-3 py-2 text-xs">
                    <div className="flex justify-between">
                      <span className="font-semibold text-slate-800">
                        {l.action}: {l.student_name}
                      </span>
                      <span className="text-slate-400">{formatDateTime(l.created_at)}</span>
                    </div>
                    <p className="text-slate-600">{l.reason}</p>
                    <p className="text-[11px] text-slate-400">By {l.changed_by_name}</p>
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
