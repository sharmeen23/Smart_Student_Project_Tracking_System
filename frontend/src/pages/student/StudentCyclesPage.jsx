import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock } from 'lucide-react';
import { cyclesApi } from '../../api/services';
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

export default function StudentCyclesPage() {
  const [cycles, setCycles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await cyclesApi.list({ page_size: 50 });
      setCycles(res.data.results || []);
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
        title="Project Cycles"
        subtitle="Browse active academic project cycles, registration deadlines, and team size rules."
      />

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : cycles.length === 0 ? (
        <EmptyState icon={CalendarClock} title="No active project cycles" description="Check back once your Coordinator opens a project cycle." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {cycles.map((c) => (
            <Card key={c.id}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-base font-bold text-slate-900">{c.name}</h3>
                  <p className="text-xs text-slate-500">
                    {c.academic_year} • {c.semester}
                  </p>
                </div>
                <StatusBadge
                  status={c.is_registration_open ? 'APPROVED' : 'WITHDRAWN'}
                  label={c.is_registration_open ? 'Registration Open' : 'Window Closed'}
                />
              </div>
              {c.description && <p className="mt-3 text-xs text-slate-600">{c.description}</p>}
              <div className="mt-4 rounded-xl bg-slate-50 p-3 text-xs space-y-1">
                <p>
                  <span className="text-slate-400">Window: </span>
                  <span className="font-medium text-slate-800">
                    {formatDateTime(c.registration_start)} – {formatDateTime(c.registration_end)}
                  </span>
                </p>
                <p>
                  <span className="text-slate-400">Allowed Team Size: </span>
                  <span className="font-bold text-blue-700">
                    {c.min_team_size} to {c.max_team_size} students
                  </span>
                </p>
              </div>
              {c.is_registration_open && (
                <div className="mt-4 flex justify-end">
                  <Link
                    to={`/student/registrations?cycle=${c.id}`}
                    className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
                  >
                    Register Team
                  </Link>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
