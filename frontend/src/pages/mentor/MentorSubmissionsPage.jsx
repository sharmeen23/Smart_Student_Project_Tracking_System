import { useEffect, useState } from 'react';
import { Download, FileCheck2, MessageSquare } from 'lucide-react';
import { submissionsApi } from '../../api/services';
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
  downloadBlob,
  formatDateTime,
} from '../../components/ui';

export default function MentorSubmissionsPage() {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [reviewing, setReviewing] = useState(null);
  const [reviewStatus, setReviewStatus] = useState('APPROVED');
  const [feedback, setFeedback] = useState('');
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const params = { page_size: 50 };
      if (statusFilter) params.status = statusFilter;
      const res = await submissionsApi.list(params);
      setItems(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [statusFilter]);

  const handleDownload = async (file) => {
    try {
      const res = await submissionsApi.downloadFile(file.id);
      downloadBlob(res.data, file.original_filename);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Unable to download file.'));
    }
  };

  const openReview = (sub) => {
    setReviewing(sub);
    setReviewStatus(sub.status === 'SUBMITTED' ? 'APPROVED' : sub.status);
    setFeedback(sub.mentor_feedback || '');
  };

  const handleSubmitReview = async (e) => {
    e.preventDefault();
    if (!reviewing) return;
    setSaving(true);
    try {
      await submissionsApi.review(reviewing.id, {
        status: reviewStatus,
        mentor_feedback: feedback,
      });
      toast.success('Submission feedback saved.');
      setReviewing(null);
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
        title="Team Submissions"
        subtitle="Download uploaded deliverables, review versions, and provide constructive feedback."
      />

      <Card>
        <div className="mb-4 flex items-center justify-between">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="SUBMITTED">Submitted</option>
            <option value="UNDER_REVIEW">Under Review</option>
            <option value="REVISION_NEEDED">Revision Needed</option>
            <option value="APPROVED">Approved</option>
          </select>
        </div>

        {loading ? (
          <LoadingSkeleton rows={4} />
        ) : error ? (
          <ErrorState message={error} onRetry={load} />
        ) : items.length === 0 ? (
          <EmptyState icon={FileCheck2} title="No submissions found" description="Submissions from your assigned teams will appear here." />
        ) : (
          <div className="space-y-4">
            {items.map((sub) => (
              <div key={sub.id} className="rounded-xl border border-slate-200 p-4">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-bold text-blue-600">{sub.team_name}</span>
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold">v{sub.version}</span>
                      <StatusBadge status={sub.status} />
                    </div>
                    <h3 className="mt-1 text-sm font-bold text-slate-900">{sub.title}</h3>
                    <p className="text-xs text-slate-500">
                      Milestone: {sub.milestone_title} • Uploaded {formatDateTime(sub.submitted_at)} by {sub.submitted_by_detail?.full_name}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => openReview(sub)}
                    className="inline-flex items-center gap-1.5 self-start rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700"
                  >
                    <MessageSquare className="h-3.5 w-3.5" /> Review & Feedback
                  </button>
                </div>

                {sub.notes && <p className="mt-2 text-xs text-slate-600">{sub.notes}</p>}

                <div className="mt-3 flex flex-wrap gap-2">
                  {sub.files?.map((f) => (
                    <button
                      key={f.id}
                      type="button"
                      onClick={() => handleDownload(f)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-blue-50 hover:text-blue-700"
                    >
                      <Download className="h-3.5 w-3.5" /> {f.original_filename} ({Math.max(1, Math.round(f.file_size / 1024))} KB)
                    </button>
                  ))}
                </div>

                {sub.mentor_feedback && (
                  <div className="mt-3 rounded-xl bg-blue-50/70 border border-blue-100 px-3 py-2 text-xs text-blue-900">
                    <span className="font-semibold">Feedback: </span>
                    {sub.mentor_feedback}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={Boolean(reviewing)} onClose={() => setReviewing(null)} title={`Review: ${reviewing?.title} (v${reviewing?.version})`}>
        <form onSubmit={handleSubmitReview} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Review Decision</label>
            <select
              value={reviewStatus}
              onChange={(e) => setReviewStatus(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              <option value="UNDER_REVIEW">Under Review</option>
              <option value="REVISION_NEEDED">Revision Needed</option>
              <option value="APPROVED">Approved</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Mentor Feedback</label>
            <textarea
              rows={4}
              value={feedback}
              onChange={(e) => setFeedback(e.target.value)}
              placeholder="Provide detailed technical and documentation feedback..."
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setReviewing(null)} className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
              {saving ? 'Saving...' : 'Submit Review'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
