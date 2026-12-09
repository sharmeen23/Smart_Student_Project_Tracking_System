import { useEffect, useState } from 'react';
import { UserCheck, UserMinus } from 'lucide-react';
import { accountsApi, mentorAssignmentsApi, teamsApi } from '../../api/services';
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

export default function CoordinatorMentorsPage() {
  const toast = useToast();
  const [teams, setTeams] = useState([]);
  const [mentors, setMentors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [assignTeam, setAssignTeam] = useState(null);
  const [mentorId, setMentorId] = useState('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [tRes, mRes] = await Promise.all([
        teamsApi.list({ is_active: true, page_size: 100 }),
        accountsApi.listMentors(),
      ]);
      setTeams(tRes.data.results || []);
      setMentors(mRes.data || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openAssign = (team) => {
    setAssignTeam(team);
    setMentorId(String(team.active_mentor?.mentor?.id || mentors[0]?.id || ''));
    setNotes(team.active_mentor?.notes || '');
  };

  const handleAssign = async (e) => {
    e.preventDefault();
    if (!assignTeam || !mentorId) return;
    setSaving(true);
    try {
      await mentorAssignmentsApi.assign({
        team: assignTeam.id,
        mentor: Number(mentorId),
        notes,
      });
      toast.success(`Mentor assigned to ${assignTeam.name}.`);
      setAssignTeam(null);
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleUnassign = async (assignmentId) => {
    try {
      await mentorAssignmentsApi.unassign(assignmentId);
      toast.success('Mentor unassigned.');
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Mentor Assignment"
        subtitle="Assign one active Mentor per approved team. One mentor can supervise multiple teams."
      />

      {loading ? (
        <LoadingSkeleton rows={5} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : teams.length === 0 ? (
        <EmptyState icon={UserCheck} title="No active teams" description="Approve student registrations to assign mentors." />
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-3 pr-4">Team & Project</th>
                  <th className="py-3 pr-4">Cycle</th>
                  <th className="py-3 pr-4">Active Mentor</th>
                  <th className="py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {teams.map((t) => (
                  <tr key={t.id} className="hover:bg-slate-50/70">
                    <td className="py-3 pr-4">
                      <p className="font-semibold text-slate-900">
                        {t.name} — {t.project_title}
                      </p>
                      <p className="text-xs text-slate-500">Leader: {t.leader?.full_name}</p>
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-600">{t.cycle_name}</td>
                    <td className="py-3 pr-4">
                      {t.active_mentor ? (
                        <div>
                          <p className="text-xs font-semibold text-emerald-700">
                            {t.active_mentor.mentor.full_name}
                          </p>
                          <p className="text-[11px] text-slate-500">{t.active_mentor.mentor.email}</p>
                        </div>
                      ) : (
                        <StatusBadge status="PENDING" label="Unassigned" />
                      )}
                    </td>
                    <td className="py-3 text-right space-x-2">
                      <button
                        type="button"
                        onClick={() => openAssign(t)}
                        className="rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                      >
                        {t.active_mentor ? 'Reassign' : 'Assign Mentor'}
                      </button>
                      {t.active_mentor && (
                        <button
                          type="button"
                          onClick={() => handleUnassign(t.active_mentor.assignment_id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-2.5 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                        >
                          <UserMinus className="h-3.5 w-3.5" /> Unassign
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Modal open={Boolean(assignTeam)} onClose={() => setAssignTeam(null)} title={`Assign Mentor to ${assignTeam?.name}`}>
        <form onSubmit={handleAssign} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Select Active Mentor</label>
            <select
              value={mentorId}
              onChange={(e) => setMentorId(e.target.value)}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white"
              required
            >
              <option value="">-- Choose Mentor --</option>
              {mentors.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.full_name} ({m.department || m.email})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Assignment Notes (optional)</label>
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Supervision expectations or schedule notes..."
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAssignTeam(null)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving || !mentorId}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
            >
              {saving ? 'Assigning...' : 'Confirm Assignment'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
