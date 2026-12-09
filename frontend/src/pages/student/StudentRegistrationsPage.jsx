import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { ClipboardCheck, Edit3, Plus, Send, Trash2, UserPlus, XCircle } from 'lucide-react';
import { accountsApi, cyclesApi, registrationsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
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

export default function StudentRegistrationsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const [searchParams] = useSearchParams();

  const [regs, setRegs] = useState([]);
  const [cycles, setCycles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [formOpen, setFormOpen] = useState(false);
  const [editingReg, setEditingReg] = useState(null);
  const [cycleId, setCycleId] = useState(searchParams.get('cycle') || '');
  const [title, setTitle] = useState('');
  const [domain, setDomain] = useState('');
  const [problemStatement, setProblemStatement] = useState('');
  const [abstract, setAbstract] = useState('');
  const [proposedSolution, setProposedSolution] = useState('');
  const [techStack, setTechStack] = useState('');
  const [members, setMembers] = useState([]);

  const [studentQuery, setStudentQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [saving, setSaving] = useState(false);

  const [withdrawTarget, setWithdrawTarget] = useState(null);
  const [withdrawReason, setWithdrawReason] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [rRes, cRes] = await Promise.all([
        registrationsApi.list({ page_size: 50 }),
        cyclesApi.list({ page_size: 50 }),
      ]);
      setRegs(rRes.data.results || []);
      const openCycles = (cRes.data.results || []).filter((c) => c.is_active);
      setCycles(openCycles);
      if (!cycleId && openCycles.length > 0) {
        const firstOpen = openCycles.find((c) => c.is_registration_open) || openCycles[0];
        setCycleId(String(firstOpen.id));
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openNewForm = () => {
    setEditingReg(null);
    const defaultCycle = cycles.find((c) => c.is_registration_open) || cycles[0];
    setCycleId(searchParams.get('cycle') || String(defaultCycle?.id || ''));
    setTitle('');
    setDomain('');
    setProblemStatement('');
    setAbstract('');
    setProposedSolution('');
    setTechStack('');
    setMembers([user]);
    setStudentQuery('');
    setSearchResults([]);
    setFormOpen(true);
  };

  const openEditForm = (reg) => {
    setEditingReg(reg);
    setCycleId(String(reg.cycle));
    setTitle(reg.title);
    setDomain(reg.domain);
    setProblemStatement(reg.problem_statement);
    setAbstract(reg.abstract);
    setProposedSolution(reg.proposed_solution);
    setTechStack(reg.tech_stack);
    setMembers(reg.members.map((m) => m.student));
    setStudentQuery('');
    setSearchResults([]);
    setFormOpen(true);
  };

  const handleSearchStudents = async (q) => {
    setStudentQuery(q);
    if (!q.trim()) {
      setSearchResults([]);
      return;
    }
    try {
      const res = await accountsApi.searchStudents(q.trim());
      setSearchResults((res.data || []).filter((s) => !members.some((m) => m.id === s.id)));
    } catch {
      // ignore
    }
  };

  const selectedCycle = cycles.find((c) => String(c.id) === String(cycleId));

  const addMember = (student) => {
    if (selectedCycle && members.length >= selectedCycle.max_team_size) {
      toast.error(`Maximum team size for this cycle is ${selectedCycle.max_team_size}.`);
      return;
    }
    if (!members.some((m) => m.id === student.id)) {
      setMembers((prev) => [...prev, student]);
    }
    setStudentQuery('');
    setSearchResults([]);
  };

  const removeMember = (studentId) => {
    if (studentId === (editingReg ? editingReg.leader.id : user.id)) {
      toast.error('Team Leader cannot be removed.');
      return;
    }
    setMembers((prev) => prev.filter((m) => m.id !== studentId));
  };

  const saveProposal = async (submitNow) => {
    if (!title.trim() || !domain.trim() || !problemStatement.trim() || !abstract.trim() || !proposedSolution.trim() || !techStack.trim()) {
      toast.error('Please fill in all proposal fields.');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        cycle: Number(cycleId),
        title,
        domain,
        problem_statement: problemStatement,
        abstract,
        proposed_solution: proposedSolution,
        tech_stack: techStack,
        member_ids: members.map((m) => m.id),
      };
      if (editingReg) {
        await registrationsApi.update(editingReg.id, payload);
        if (submitNow) {
          await registrationsApi.submit(editingReg.id);
          toast.success('Proposal updated and submitted!');
        } else {
          toast.success('Proposal changes saved.');
        }
      } else {
        await registrationsApi.create({ ...payload, submit: submitNow });
        toast.success(submitNow ? 'Team registration submitted for review!' : 'Registration saved as draft.');
      }
      setFormOpen(false);
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleSubmitDraft = async (regId) => {
    try {
      await registrationsApi.submit(regId);
      toast.success('Registration submitted for Coordinator review.');
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const handleWithdraw = async (e) => {
    e.preventDefault();
    if (!withdrawTarget) return;
    try {
      await registrationsApi.withdraw(withdrawTarget.id, { reason: withdrawReason });
      toast.success('Registration withdrawn.');
      setWithdrawTarget(null);
      setWithdrawReason('');
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Team Registration"
        subtitle="Create a team proposal as Team Leader, add teammates by enrollment number, and track review history."
        actions={
          <button
            type="button"
            onClick={openNewForm}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" /> New Team Registration
          </button>
        }
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : regs.length === 0 ? (
        <EmptyState
          icon={ClipboardCheck}
          title="No team registrations yet"
          description="Start a new team registration as Team Leader or ask your Team Leader to include your enrollment number."
          action={
            <button
              type="button"
              onClick={openNewForm}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white"
            >
              Create Team Registration
            </button>
          }
        />
      ) : (
        <div className="space-y-4">
          {regs.map((reg) => {
            const isLeader = reg.leader?.id === user?.id;
            const editable = isLeader && ['DRAFT', 'PENDING', 'REVISION_REQUESTED', 'RESUBMITTED'].includes(reg.status);
            const canSubmit = isLeader && ['DRAFT', 'REVISION_REQUESTED'].includes(reg.status);
            const canWithdraw = isLeader && ['DRAFT', 'PENDING', 'REVISION_REQUESTED', 'RESUBMITTED'].includes(reg.status);

            return (
              <Card key={reg.id}>
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-base font-bold text-slate-900">{reg.title}</h3>
                      <StatusBadge status={reg.status} />
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      {reg.cycle_name} • Domain: {reg.domain} • Stack: {reg.tech_stack}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {editable && (
                      <button
                        type="button"
                        onClick={() => openEditForm(reg)}
                        className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <Edit3 className="h-3.5 w-3.5" /> Edit Proposal & Team
                      </button>
                    )}
                    {canSubmit && (
                      <button
                        type="button"
                        onClick={() => handleSubmitDraft(reg.id)}
                        className="inline-flex items-center gap-1 rounded-xl bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                      >
                        <Send className="h-3.5 w-3.5" /> {reg.status === 'REVISION_REQUESTED' ? 'Resubmit' : 'Submit'}
                      </button>
                    )}
                    {canWithdraw && (
                      <button
                        type="button"
                        onClick={() => {
                          setWithdrawTarget(reg);
                          setWithdrawReason('');
                        }}
                        className="inline-flex items-center gap-1 rounded-xl border border-rose-200 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Withdraw
                      </button>
                    )}
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-xl bg-slate-50 p-3 space-y-1.5">
                    <p className="font-semibold text-slate-800">
                      Team Members ({reg.members.length} / {reg.cycle_min_team_size}–{reg.cycle_max_team_size})
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {reg.members.map((m) => (
                        <span
                          key={m.id}
                          className={`rounded-lg border px-2 py-1 text-[11px] font-medium ${
                            m.is_leader
                              ? 'border-blue-200 bg-blue-50 text-blue-800'
                              : 'border-slate-200 bg-white text-slate-700'
                          }`}
                        >
                          {m.student.full_name} ({m.student.enrollment_number}) {m.is_leader ? '★ Leader' : ''}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="rounded-xl bg-slate-50 p-3 space-y-1.5">
                    <p className="font-semibold text-slate-800">Review Timeline</p>
                    {reg.reviews.length === 0 ? (
                      <p className="text-slate-400">Draft saved; not submitted yet.</p>
                    ) : (
                      <div className="space-y-1 max-h-28 overflow-y-auto">
                        {reg.reviews.map((rev) => (
                          <div key={rev.id} className="text-[11px] text-slate-600">
                            <span className="font-semibold text-slate-800">{rev.action}</span> — {rev.comments}{' '}
                            <span className="text-slate-400">({formatDateTime(rev.created_at)})</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Create / Edit Registration Modal */}
      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editingReg ? 'Edit Team Proposal' : 'New Team Registration'}
        maxWidth="max-w-3xl"
      >
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Project Cycle</label>
              <select
                value={cycleId}
                disabled={Boolean(editingReg)}
                onChange={(e) => setCycleId(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm disabled:bg-slate-100"
              >
                {cycles.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.min_team_size}–{c.max_team_size} members)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Domain</label>
              <input
                value={domain}
                onChange={(e) => setDomain(e.target.value)}
                placeholder="e.g. Artificial Intelligence, FinTech"
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Project Title</label>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Enter concise project title"
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Technology Stack</label>
              <input
                value={techStack}
                onChange={(e) => setTechStack(e.target.value)}
                placeholder="React, Django, SQLite, Tailwind"
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Problem Statement</label>
            <textarea
              rows={2}
              value={problemStatement}
              onChange={(e) => setProblemStatement(e.target.value)}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Abstract</label>
            <textarea
              rows={2}
              value={abstract}
              onChange={(e) => setAbstract(e.target.value)}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Proposed Solution</label>
            <textarea
              rows={2}
              value={proposedSolution}
              onChange={(e) => setProposedSolution(e.target.value)}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>

          {/* Team Member Search */}
          <div className="rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs font-bold text-slate-800">
                Team Members ({members.length} selected
                {selectedCycle ? ` • Required ${selectedCycle.min_team_size}–${selectedCycle.max_team_size}` : ''})
              </p>
            </div>

            <div className="relative">
              <input
                value={studentQuery}
                onChange={(e) => handleSearchStudents(e.target.value)}
                placeholder="Search teammates by enrollment number or name..."
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
              />
              {searchResults.length > 0 && (
                <div className="mt-1 max-h-36 overflow-y-auto rounded-xl border border-slate-200 bg-white divide-y shadow-sm">
                  {searchResults.map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => addMember(s)}
                      className="flex w-full items-center justify-between px-3 py-2 text-left text-xs hover:bg-blue-50"
                    >
                      <span>
                        <span className="font-semibold text-slate-900">{s.full_name}</span>{' '}
                        <span className="font-mono text-slate-500">({s.enrollment_number})</span>
                      </span>
                      <UserPlus className="h-4 w-4 text-blue-600" />
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="space-y-1.5">
              {members.map((m) => {
                const isLead = m.id === (editingReg ? editingReg.leader.id : user.id);
                return (
                  <div key={m.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                    <span>
                      <span className="font-semibold text-slate-900">{m.full_name}</span>
                      <span className="ml-2 font-mono text-slate-500">{m.enrollment_number}</span>
                      {isLead && (
                        <span className="ml-2 rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-bold text-blue-700">
                          LEADER
                        </span>
                      )}
                    </span>
                    {!isLead && (
                      <button
                        type="button"
                        onClick={() => removeMember(m.id)}
                        className="text-rose-600 hover:text-rose-700"
                        title="Remove member"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <div className="flex flex-wrap justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setFormOpen(false)}
              className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => saveProposal(false)}
              className="rounded-xl border border-blue-200 bg-blue-50 px-4 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100"
            >
              Save Draft
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => saveProposal(true)}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              {editingReg?.status === 'REVISION_REQUESTED' ? 'Save & Resubmit' : 'Submit Registration'}
            </button>
          </div>
        </div>
      </Modal>

      {/* Withdraw Unapproved Registration */}
      <Modal open={Boolean(withdrawTarget)} onClose={() => setWithdrawTarget(null)} title="Withdraw Registration">
        <form onSubmit={handleWithdraw} className="space-y-4">
          <p className="text-xs text-slate-600">
            Provide a reason to withdraw <strong>{withdrawTarget?.title}</strong>. Academic records remain preserved.
          </p>
          <textarea
            rows={3}
            required
            value={withdrawReason}
            onChange={(e) => setWithdrawReason(e.target.value)}
            placeholder="Reason for withdrawing..."
            className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setWithdrawTarget(null)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button type="submit" className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white">
              Confirm Withdraw
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
