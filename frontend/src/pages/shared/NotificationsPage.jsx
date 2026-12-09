import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, CheckCheck } from 'lucide-react';
import { notificationsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  PageHeader,
  PaginationControls,
  StatusBadge,
  formatDateTime,
} from '../../components/ui';

export default function NotificationsPage() {
  const toast = useToast();
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [filterUnread, setFilterUnread] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async (targetPage = page) => {
    setLoading(true);
    setError('');
    try {
      const params = { page: targetPage };
      if (filterUnread) params.is_read = false;
      const res = await notificationsApi.list(params);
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
  }, [page, filterUnread]);

  const markAllRead = async () => {
    try {
      await notificationsApi.markAllRead();
      toast.success('All notifications marked as read.');
      load(page);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const openNotification = async (n) => {
    try {
      if (!n.is_read) await notificationsApi.markRead(n.id);
      if (n.link) navigate(n.link);
      else load(page);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Notifications"
        subtitle="Real-time alerts for registrations, mentor assignments, deadlines, submissions, and marks."
        actions={
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setPage(1);
                setFilterUnread((v) => !v);
              }}
              className={`rounded-xl border px-3 py-2 text-xs font-semibold ${
                filterUnread
                  ? 'border-blue-600 bg-blue-50 text-blue-700'
                  : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
              }`}
            >
              {filterUnread ? 'Showing Unread Only' : 'Filter: Unread'}
            </button>
            <button
              type="button"
              onClick={markAllRead}
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <CheckCheck className="h-4 w-4" /> Mark All Read
            </button>
          </div>
        }
      />

      <Card>
        {loading ? (
          <LoadingSkeleton rows={5} />
        ) : error ? (
          <ErrorState message={error} onRetry={() => load(page)} />
        ) : items.length === 0 ? (
          <EmptyState
            icon={Bell}
            title="No notifications"
            description="You're all caught up. Important workflow updates will appear here."
          />
        ) : (
          <div className="divide-y divide-slate-100">
            {items.map((n) => (
              <div
                key={n.id}
                onClick={() => openNotification(n)}
                className={`cursor-pointer rounded-xl px-4 py-3.5 transition hover:bg-slate-50 ${
                  !n.is_read ? 'bg-blue-50/40' : ''
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {!n.is_read && <span className="h-2 w-2 rounded-full bg-blue-600" />}
                    <span className="text-sm font-semibold text-slate-900">{n.title}</span>
                    <StatusBadge status="SUBMITTED" label={n.category} />
                  </div>
                  <span className="text-xs text-slate-400">{formatDateTime(n.created_at)}</span>
                </div>
                <p className="mt-1 text-xs text-slate-600">{n.message}</p>
              </div>
            ))}
          </div>
        )}
        <PaginationControls page={page} totalCount={count} onPageChange={setPage} />
      </Card>
    </div>
  );
}
