import { useEffect, useState } from 'react';
import { Download, FileBarChart2 } from 'lucide-react';
import { cyclesApi, reportsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  PageHeader,
  downloadBlob,
} from '../../components/ui';

const REPORT_TABS = [
  { id: 'team-wise', label: 'Team-wise' },
  { id: 'student-wise', label: 'Student-wise' },
  { id: 'mentor-wise', label: 'Mentor-wise' },
  { id: 'cycle-wise', label: 'Project-Cycle-wise' },
  { id: 'evaluations', label: 'Evaluations' },
];

export default function CoordinatorReportsPage() {
  const toast = useToast();
  const [activeTab, setActiveTab] = useState('team-wise');
  const [cycles, setCycles] = useState([]);
  const [cycleFilter, setCycleFilter] = useState('');
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    cyclesApi.list({ page_size: 50 }).then((r) => setCycles(r.data.results || [])).catch(() => {});
  }, []);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const params = cycleFilter && activeTab !== 'cycle-wise' ? { cycle: cycleFilter } : {};
      const res = await reportsApi.getReport(activeTab, params);
      setRows(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [activeTab, cycleFilter]);

  const handleExport = async () => {
    try {
      const params = cycleFilter && activeTab !== 'cycle-wise' ? { cycle: cycleFilter } : {};
      const res = await reportsApi.exportCsv(activeTab, params);
      downloadBlob(res.data, `${activeTab}_report.csv`);
      toast.success('CSV report downloaded.');
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const columns = rows.length > 0 ? Object.keys(rows[0]) : [];

  return (
    <div>
      <PageHeader
        title="Reports & CSV Export"
        subtitle="Generate real-time database reports across teams, students, mentors, cycles, and evaluations."
        actions={
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <Download className="h-4 w-4" /> Export CSV
          </button>
        }
      />

      <div className="mb-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {REPORT_TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setActiveTab(t.id)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                activeTab === t.id
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {activeTab !== 'cycle-wise' && (
          <select
            value={cycleFilter}
            onChange={(e) => setCycleFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs"
          >
            <option value="">All Project Cycles</option>
            {cycles.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        )}
      </div>

      <Card>
        {loading ? (
          <LoadingSkeleton rows={5} />
        ) : error ? (
          <ErrorState message={error} onRetry={load} />
        ) : rows.length === 0 ? (
          <EmptyState icon={FileBarChart2} title="No report records found" description="Records will appear as teams and evaluations are created." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 uppercase text-slate-400">
                <tr>
                  {columns.map((col) => (
                    <th key={col} className="py-3 pr-4 whitespace-nowrap">
                      {col.replaceAll('_', ' ')}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/70">
                    {columns.map((col) => (
                      <td key={col} className="py-2.5 pr-4 whitespace-nowrap text-slate-700">
                        {row[col] === null || row[col] === undefined ? '—' : String(row[col])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
