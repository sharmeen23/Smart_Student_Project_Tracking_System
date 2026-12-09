import { useEffect, useState } from 'react';
import { Download, Upload } from 'lucide-react';
import { milestonesApi, submissionsApi, teamsApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  PageHeader,
  StatusBadge,
  downloadBlob,
  formatDateTime,
} from '../../components/ui';

export default function StudentSubmissionsPage() {
  const { user } = useAuth();
  const toast = useToast();

  const [teams, setTeams] = useState([]);
  const [milestones, setMilestones] = useState([]);
  const [submissions, setSubmissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [teamId, setTeamId] = useState('');
  const [milestoneId, setMilestoneId] = useState('');
  const [title, setTitle] = useState('');
  const [notes, setNotes] = useState('');
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [tRes, mRes, sRes] = await Promise.all([
        teamsApi.list({ is_active: true, page_size: 20 }),
        milestonesApi.list({ page_size: 100 }),
        submissionsApi.list({ page_size: 100 }),
      ]);
      const tList = tRes.data.results || [];
      const mList = mRes.data.results || [];
      setTeams(tList);
      setMilestones(mList);
      setSubmissions(sRes.data.results || []);
      if (tList.length > 0 && !teamId) setTeamId(String(tList[0].id));
      if (mList.length > 0 && !milestoneId) setMilestoneId(String(mList[0].id));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const currentTeam = teams.find((t) => String(t.id) === String(teamId));
  const isLeader = currentTeam?.leader?.id === user?.id;

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!teamId || !milestoneId) {
      toast.error('Select a team and milestone.');
      return;
    }
    if (!files.length) {
      toast.error('Please select at least one file (PDF, DOCX, PPTX, ZIP).');
      return;
    }
    const fd = new FormData();
    fd.append('team', teamId);
    fd.append('milestone', milestoneId);
    fd.append('title', title || 'Project Submission');
    fd.append('notes', notes);
    Array.from(files).forEach((f) => fd.append('files', f));

    setUploading(true);
    try {
      await submissionsApi.create(fd);
      toast.success('Submission uploaded successfully!');
      setTitle('');
      setNotes('');
      setFiles([]);
      e.target.reset();
      load();
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const handleDownload = async (file) => {
    try {
      const res = await submissionsApi.downloadFile(file.id);
      downloadBlob(res.data, file.original_filename);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  if (loading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (teams.length === 0) {
    return (
      <EmptyState
        icon={Upload}
        title="No active team found"
        description="Submissions become available once your team registration is approved."
      />
    );
  }

  return (
    <div>
      <PageHeader
        title="Project Submissions"
        subtitle="Upload versioned deliverables (PDF, DOCX, PPTX, ZIP) and review mentor feedback."
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card title="Upload New Version" subtitle={isLeader ? 'You are the Team Leader' : 'Only Team Leader can upload'}>
          {!isLeader ? (
            <p className="text-xs text-slate-500">
              Your Team Leader ({currentTeam?.leader?.full_name}) submits files on behalf of the team. You can still view all versions and feedback here.
            </p>
          ) : milestones.length === 0 ? (
            <p className="text-xs text-slate-500">No milestones created by Coordinator yet.</p>
          ) : (
            <form onSubmit={handleUpload} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Milestone</label>
                <select
                  value={milestoneId}
                  onChange={(e) => setMilestoneId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
                >
                  {milestones.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.title}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Submission Title</label>
                <input
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. SRS Document Final"
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Notes</label>
                <textarea
                  rows={2}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Summary of changes in this version..."
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Files (PDF, DOCX, PPTX, ZIP, TXT, MD • Max 15MB)
                </label>
                <input
                  type="file"
                  multiple
                  accept=".pdf,.docx,.pptx,.zip,.txt,.md"
                  onChange={(e) => setFiles(e.target.files)}
                  className="w-full text-xs text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-blue-50 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-blue-700"
                />
              </div>
              <button
                type="submit"
                disabled={uploading}
                className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-blue-600 py-2.5 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
              >
                <Upload className="h-4 w-4" /> {uploading ? 'Uploading...' : 'Upload Submission'}
              </button>
            </form>
          )}
        </Card>

        <Card className="lg:col-span-2" title="Submission History & Mentor Feedback">
          {submissions.length === 0 ? (
            <EmptyState icon={Upload} title="No submissions uploaded yet" description="Uploaded versions will appear here with mentor feedback." />
          ) : (
            <div className="space-y-4">
              {submissions.map((sub) => (
                <div key={sub.id} className="rounded-xl border border-slate-200 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-blue-50 px-2 py-0.5 text-xs font-bold text-blue-700">
                        v{sub.version}
                      </span>
                      <h4 className="text-sm font-bold text-slate-900">{sub.title}</h4>
                    </div>
                    <StatusBadge status={sub.status} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {sub.milestone_title} • Uploaded {formatDateTime(sub.submitted_at)}
                  </p>
                  {sub.notes && <p className="mt-2 text-xs text-slate-600">{sub.notes}</p>}

                  <div className="mt-3 flex flex-wrap gap-2">
                    {sub.files?.map((f) => (
                      <button
                        key={f.id}
                        type="button"
                        onClick={() => handleDownload(f)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-blue-50"
                      >
                        <Download className="h-3.5 w-3.5" /> {f.original_filename}
                      </button>
                    ))}
                  </div>

                  {sub.mentor_feedback && (
                    <div className="mt-3 rounded-xl border border-blue-100 bg-blue-50/70 p-3 text-xs text-blue-900">
                      <p className="font-semibold">
                        Mentor Feedback ({sub.reviewed_by_name}):
                      </p>
                      <p className="mt-0.5">{sub.mentor_feedback}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
