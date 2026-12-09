import { useEffect, useState } from 'react';
import { CheckCircle2, ClipboardCheck, Eye, Search, UserPlus, XCircle } from 'lucide-react';
import { accountsApi, registrationsApi } from '../../api/services';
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

export default function CoordinatorRegistrationsPage() {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [selected, setSelected] = useState(null);
  const [decisionNote, setDecisionNote] = useState('');
  const [busy, setBusy] = useState(false);

  // Member editing state (pre-approval)
  const [memberQuery, setMemberQuery] = useState('');
  const [studentResults, setStudentResults] = useState([]);
  const [editReason, setEditReason] = useState('');
  const [newLeaderId, setNewLeaderId] = useState('');

  const load = async (targetPage = page) => {
    setLoading(true);
    setError('');
    try {
      const params = { page: targetPage };
      if (statusFilter) params.status = statusFilter;
      if (search.trim()) params.search = search.trim();
      const res = await registrationsApi.list(params);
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

  const openDetail = (reg) => {
    setSelected(reg);
    setDecisionNote('');
    setEditReason('');
    setNewLeaderId(String(reg.leader?.id || ''));
    setMemberQuery('');
    setStudentResults([]);
  };

  const handleAction = async (actionType) => {
    if (!selected) return;
    setBusy(true);
    try {
      let res;
      if (actionType === 'approve') {
        res = await registrationsApi.approve(selected.id, { comments: decisionNote });
        toast.success('Registration approved and official Project/Team created!');
      } else if (actionType === 'revision') {
        res = await registrationsApi.requestRevision(selected.id, { comments: decisionNote });
        toast.success('Revision requested.');
      } else if (actionType === 'reject') {
        res = await registrationsApi.reject(selected.id, { comments: decisionNote });
        toast.success('Registration rejected.');
      } else if (actionType === 'withdraw') {
        res = await registrationsApi.withdraw(selected.id, { reason: decisionNote });
        toast.success('Registration withdrawn.');
      }
      setSelected(res.data);
      load(page);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const searchStudents = async (q) => {
    setMemberQuery(q);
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

  const handleEditMembers = async ({ addId = null, removeId = null, leaderId = null }) => {
    if (!selected) return;
    if (!editReason.trim()) {
      toast.error('Please enter a reason before editing team members.');
      return;
    }
    setBusy(true);
    try {
      const res = await registrationsApi.editMembers(selected.id, {
        add_student_ids: addId ? [addId] : [],
        remove_student_ids: removeId ? [removeId] : [],
        new_leader_id: leaderId ? Number(leaderId) : null,
        reason: editReason.trim(),
      });
      setSelected(res.data);
      setEditReason('');
      toast.success('Team members updated.');
      load(page);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const canReview = selected && ['PENDING', 'RESUBMITTED'].includes(selected.status);
  const canEditMembers = selected && ['DRAFT', 'PENDING', 'REVISION_REQUESTED', 'RESUBMITTED'].includes(selected.status);

  return (
    <div>
      <PageHeader
        title="Team Registrations"
        subtitle="Review proposals, edit pre-approval members, request revisions, or approve into official projects."
      />

      <Card>
        <div className="mb-4 flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && load(1)}
              placeholder="Search title, domain, leader..."
              className="w-full rounded-xl border border-slate-200 pl-9 pr-3 py-2 text-sm"
            />
          </div>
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
            <option value="RESUBMITTED">Resubmitted</option>
            <option value="REVISION_REQUESTED">Revision Requested</option>
            <option value="APPROVED">Approved</option>
            <option value="REJECTED">Rejected</option>
            <option value="WITHDRAWN">Withdrawn</option>
            <option value="DRAFT">Draft</option>
          </select>
          <button
            type="button"
            onClick={() => load(1)}
            className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white"
          >
            Search
          </button>
        </div>

        {loading ? (
          <LoadingSkeleton rows={5} />
        ) : error ? (
          <ErrorState message={error} onRetry={() => load(page)} />
        ) : items.length === 0 ? (
          <EmptyState icon={ClipboardCheck} title="No registrations found" description="Registrations matching your filter will appear here." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-3 pr-4">Project Title</th>
                  <th className="py-3 pr-4">Cycle</th>
                  <th className="py-3 pr-4">Leader</th>
                  <th className="py-3 pr-4">Members</th>
                  <th className="py-3 pr-4">Status</th>
                  <th className="py-3 text-right">Review</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((reg) => (
                  <tr key={reg.id} className="hover:bg-slate-50/70">
                    <td className="py-3 pr-4">
                      <p className="font-semibold text-slate-900">{reg.title}</p>
                      <p className="text-xs text-slate-500">{reg.domain}</p>
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-600">{reg.cycle_name}</td>
                    <td className="py-3 pr-4 text-xs">
                      <p className="font-medium text-slate-800">{reg.leader?.full_name}</p>
                      <p className="text-slate-400 font-mono">{reg.leader?.enrollment_number}</p>
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-700">
                      {reg.members?.length} ({reg.cycle_min_team_size}–{reg.cycle_max_team_size})
                    </td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={reg.status} />
                    </td>
                    <td className="py-3 text-right">
                      <button
                        type="button"
                        onClick={() => openDetail(reg)}
                        className="inline-flex items-center gap-1 rounded-lg border border-blue-200 px-3 py-1.5 text-xs font-semibold text-blue-700 hover:bg-blue-50"
                      >
                        <Eye className="h-3.5 w-3.5" /> Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <PaginationControls page={page} totalCount={count} onPageChange={setPage} />
      </Card>

      <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title={selected?.title || 'Registration Details'} maxWidth="max-w-3xl">
        {selected && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 p-3 text-xs">
              <div>
                <span className="font-semibold text-slate-800">{selected.cycle_name}</span>
                <span className="mx-2 text-slate-300">|</span>
                <span className="text-slate-600">Domain: {selected.domain}</span>
                <span className="mx-2 text-slate-300">|</span>
                <span className="text-slate-600">Stack: {selected.tech_stack}</span>
              </div>
              <StatusBadge status={selected.status} />
            </div>

            <div className="grid grid-cols-1 gap-3 text-xs">
              <div>
                <p className="font-semibold text-slate-700">Problem Statement</p>
                <p className="mt-1 text-slate-600 whitespace-pre-line">{selected.problem_statement}</p>
              </div>
              <div>
                <p className="font-semibold text-slate-700">Abstract</p>
                <p className="mt-1 text-slate-600 whitespace-pre-line">{selected.abstract}</p>
              </div>
              <div>
                <p className="font-semibold text-slate-700">Proposed Solution</p>
                <p className="mt-1 text-slate-600 whitespace-pre-line">{selected.proposed_solution}</p>
              </div>
            </div>

            {/* Members */}
            <div className="rounded-xl border border-slate-200 p-4">
              <h4 className="text-sm font-semibold text-slate-900 mb-2">
                Team Members ({selected.members.length} / {selected.cycle_min_team_size}–{selected.cycle_max_team_size})
              </h4>
              <div className="space-y-2">
                {selected.members.map((m) => (
                  <div key={m.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                    <div>
                      <span className="font-semibold text-slate-800">{m.student.full_name}</span>
                      <span className="ml-2 font-mono text-slate-500">{m.student.enrollment_number}</span>
                      {m.is_leader && (
                        <span className="ml-2 rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-bold text-blue-700">
                          LEADER
                        </span>
                      )}
                    </div>
                    {canEditMembers && !m.is_leader && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleEditMembers({ removeId: m.student.id })}
                        className="text-rose-600 hover:underline font-semibold"
                      >
                        Remove
                      </button>
                    )}
                  </div>
                ))}
              </div>

              {canEditMembers && (
                <div className="mt-4 pt-3 border-t border-slate-100 space-y-3">
                  <p className="text-xs font-semibold text-slate-700">Coordinator Member Edit (Reason Required)</p>
                  <input
                    value={editReason}
                    onChange={(e) => setEditReason(e.target.value)}
                    placeholder="Reason for membership or leader change..."
                    className="w-full rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
                  />
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <div>
                      <input
                        value={memberQuery}
                        onChange={(e) => searchStudents(e.target.value)}
                        placeholder="Add student by enrollment/name..."
                        className="w-full rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
                      />
                      {studentResults.length > 0 && (
                        <div className="mt-1 max-h-32 overflow-y-auto rounded-lg border border-slate-200 bg-white divide-y">
                          {studentResults.map((s) => (
                            <button
                              key={s.id}
                              type="button"
                              onClick={() => handleEditMembers({ addId: s.id })}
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
                    <div className="flex gap-1.5 items-start">
                      <select
                        value={newLeaderId}
                        onChange={(e) => setNewLeaderId(e.target.value)}
                        className="flex-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs bg-white"
                      >
                        {selected.members.map((m) => (
                          <option key={m.student.id} value={m.student.id}>
                            {m.student.full_name}
                          </option>
                        ))}
                      </select>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleEditMembers({ leaderId: newLeaderId })}
                        className="rounded-lg bg-slate-800 px-2.5 py-1.5 text-xs font-semibold text-white"
                      >
                        Set Leader
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Review History */}
            {selected.reviews?.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Review History</h4>
                <div className="space-y-2 max-h-40 overflow-y-auto">
                  {selected.reviews.map((rev) => (
                    <div key={rev.id} className="rounded-lg bg-slate-50 px-3 py-2 text-xs">
                      <div className="flex justify-between">
                        <span className="font-semibold text-slate-800">{rev.action}</span>
                        <span className="text-slate-400">{formatDateTime(rev.created_at)}</span>
                      </div>
                      <p className="text-slate-600 mt-0.5">{rev.comments}</p>
                      <p className="text-[11px] text-slate-400 mt-0.5">By {rev.reviewer_name}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Decision Controls */}
            {selected.status !== 'WITHDRAWN' && selected.status !== 'REJECTED' && (
              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
                <label className="block text-xs font-semibold text-slate-700">
                  Review Comments / Decision Reason
                </label>
                <textarea
                  rows={2}
                  value={decisionNote}
                  onChange={(e) => setDecisionNote(e.target.value)}
                  placeholder="Comments for the team (required for revision, rejection, or withdrawal)..."
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs"
                />
                <div className="flex flex-wrap justify-end gap-2">
                  {canReview && (
                    <>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleAction('revision')}
                        className="rounded-xl border border-orange-300 bg-orange-50 px-3.5 py-2 text-xs font-semibold text-orange-800 hover:bg-orange-100"
                      >
                        Request Revision
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleAction('reject')}
                        className="inline-flex items-center gap-1 rounded-xl border border-rose-300 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Reject
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleAction('approve')}
                        className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve & Create Team
                      </button>
                    </>
                  )}
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleAction('withdraw')}
                    className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    Withdraw
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
