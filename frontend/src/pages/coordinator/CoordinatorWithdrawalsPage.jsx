import { useEffect, useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import { registrationsApi } from '../../api/services';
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

export default function CoordinatorWithdrawalsPage() {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(null);
  const [reviewNote, setReviewNote] = useState('');
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await registrationsApi.listWithdrawalRequests({ page_size: 50 });
      setItems(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleDecision = async (decision) => {
    if (!selected) return;
    setSaving(true);
    try {
      await registrationsApi.reviewWithdrawalRequest(selected.id, {
        decision,
        review_note: reviewNote,
      });
      toast.success(`Withdrawal request ${decision.toLowerCase()}.`);
      setSelected(null);
      setReviewNote('');
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Withdrawal Requests"
        subtitle="Review formal withdrawal requests submitted by leaders of approved teams."
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={XCircle}
          title="No withdrawal requests"
          description="Requests from approved teams will appear here for coordinator decision."
        />
      ) : (
        <Card>
          <div className="divide-y divide-slate-100">
            {items.map((wr) => (
              <div key={wr.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 py-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-sm font-bold text-slate-900">{wr.registration_title}</h3>
                    <StatusBadge status={wr.status} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {wr.cycle_name} • Requested by {wr.requested_by_name} on {formatDateTime(wr.created_at)}
                  </p>
                  <p className="mt-1.5 text-xs text-slate-700">Reason: {wr.reason}</p>
                  {wr.review_note && (
                    <p className="mt-1 text-xs text-blue-700">Review note: {wr.review_note}</p>
                  )}
                </div>
                {wr.status === 'PENDING' && (
                  <button
                    type="button"
                    onClick={() => {
                      setSelected(wr);
                      setReviewNote('');
                    }}
                    className="self-start rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700"
                  >
                    Review Request
                  </button>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}

      <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title="Process Withdrawal Request">
        {selected && (
          <div className="space-y-4">
            <div className="rounded-xl bg-slate-50 p-3 text-xs space-y-1">
              <p className="font-semibold text-slate-900">{selected.registration_title}</p>
              <p className="text-slate-600">Reason: {selected.reason}</p>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Coordinator Review Note</label>
              <textarea
                rows={3}
                value={reviewNote}
                onChange={(e) => setReviewNote(e.target.value)}
                placeholder="Note explaining approval or rejection..."
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                disabled={saving}
                onClick={() => handleDecision('REJECTED')}
                className="inline-flex items-center gap-1 rounded-xl border border-rose-300 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700"
              >
                <XCircle className="h-3.5 w-3.5" /> Reject Request
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={() => handleDecision('APPROVED')}
                className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white"
              >
                <CheckCircle2 className="h-3.5 w-3.5" /> Approve Withdrawal
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
