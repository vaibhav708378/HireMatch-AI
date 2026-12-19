import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, Briefcase, FileSearch, GitCompare, Trash2 } from 'lucide-react';
import { api } from '../api/client';
import ConfirmDialog from '../components/ConfirmDialog';
import { useToast } from '../context/ToastContext';

export default function JobAnalyzerPage() {
  const toast = useToast();
  const [form, setForm] = useState({
    job_title: '',
    company: '',
    location: '',
    experience_required: '',
    job_description: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [savedJobs, setSavedJobs] = useState([]);
  const [deleteTarget, setDeleteTarget] = useState(null);

  const loadJobs = async () => {
    try {
      const data = await api.get('/jobs?limit=30');
      setSavedJobs(data.items || []);
    } catch {
      // handled quietly
    }
  };

  useEffect(() => {
    loadJobs();
  }, []);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setError('');
    if (form.job_title.trim().length < 2) {
      setError('Please enter a job title.');
      return;
    }
    if (form.job_description.trim().length < 20) {
      setError('Please paste a job description (at least 20 characters).');
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.post('/jobs/analyze', form);
      setResult(res.job);
      toast.success('Job description analyzed and saved.');
      loadJobs();
    } catch (err) {
      setError(err.message || 'Unable to analyze job description.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteJob = async () => {
    if (!deleteTarget) return;
    try {
      await api.del(`/jobs/${deleteTarget.id}`);
      setSavedJobs((prev) => prev.filter((j) => j.id !== deleteTarget.id));
      if (result?.id === deleteTarget.id) setResult(null);
      toast.success('Saved job removed.');
    } catch (err) {
      toast.error(err.message || 'Failed to delete job.');
    } finally {
      setDeleteTarget(null);
    }
  };

  const handleSaveToTracker = async (job) => {
    try {
      await api.post('/applications', {
        job_id: job.id,
        company: job.company !== 'Not specified' ? job.company : 'Unknown Company',
        job_title: job.job_title,
        location: job.location !== 'Not specified' ? job.location : '',
        job_description: job.job_description,
        status: 'Interested',
      });
      toast.success('Saved job added to Application Tracker.');
    } catch (err) {
      toast.error(err.message || 'Could not save to tracker.');
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Job Description Analyzer</h1>
          <p className="page-subtitle">
            Paste any job description to extract required skills, preferred skills, experience, education, responsibilities, and keywords.
          </p>
        </div>
      </div>

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <div className="card">
          <h3 className="mb-3">Submit Job Description</h3>

          {error && (
            <div className="alert alert-danger mb-3" role="alert">
              <AlertCircle size={17} /> <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleAnalyze}>
            <div className="form-row">
              <div className="form-group">
                <label className="form-label" htmlFor="jd-title">Job title *</label>
                <input
                  id="jd-title"
                  className="input"
                  placeholder="e.g. Junior Python & AI Engineer"
                  value={form.job_title}
                  onChange={(e) => setForm({ ...form, job_title: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="jd-company">Company name</label>
                <input
                  id="jd-company"
                  className="input"
                  placeholder="e.g. Acme Tech"
                  value={form.company}
                  onChange={(e) => setForm({ ...form, company: e.target.value })}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label className="form-label" htmlFor="jd-location">Location</label>
                <input
                  id="jd-location"
                  className="input"
                  placeholder="e.g. Pune / Remote"
                  value={form.location}
                  onChange={(e) => setForm({ ...form, location: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="jd-exp">Experience requirement</label>
                <input
                  id="jd-exp"
                  className="input"
                  placeholder="e.g. 0-2 years / Fresher"
                  value={form.experience_required}
                  onChange={(e) => setForm({ ...form, experience_required: e.target.value })}
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="jd-text">Job description *</label>
              <textarea
                id="jd-text"
                className="textarea"
                style={{ minHeight: 200 }}
                placeholder="Paste the full job description including responsibilities, requirements, and preferred skills..."
                value={form.job_description}
                onChange={(e) => setForm({ ...form, job_description: e.target.value })}
                required
              />
            </div>

            <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
              <FileSearch size={16} /> {submitting ? 'Analyzing…' : 'Analyze Job Description'}
            </button>
          </form>
        </div>

        <div>
          {result ? (
            <div className="card mb-4">
              <div className="card-header">
                <div>
                  <h3>{result.job_title}</h3>
                  <p className="text-xs text-muted">{result.company} · {result.location}</p>
                </div>
                <div className="flex gap-2">
                  <Link to={`/matching?jobId=${result.id}`} className="btn btn-primary btn-sm">
                    <GitCompare size={14} /> Match
                  </Link>
                  <button className="btn btn-secondary btn-sm" onClick={() => handleSaveToTracker(result)}>
                    <Briefcase size={14} /> Track
                  </button>
                </div>
              </div>

              <div className="form-row mb-3">
                <div>
                  <div className="text-xs text-muted">Experience</div>
                  <strong>{result.experience_requirements?.label || 'Not specified'}</strong>
                </div>
                <div>
                  <div className="text-xs text-muted">Education</div>
                  <strong>{result.education_requirements?.summary || 'Not specified'}</strong>
                </div>
              </div>

              <div className="mb-3">
                <div className="text-xs text-muted mb-1">Required Technical Skills</div>
                <div className="chip-list">
                  {result.required_skills_display?.length ? result.required_skills_display.map((s) => (
                    <span key={s} className="badge badge-indigo">{s}</span>
                  )) : <span className="text-sm text-muted">None detected</span>}
                </div>
              </div>

              <div className="mb-3">
                <div className="text-xs text-muted mb-1">Preferred / Nice-to-Have Skills</div>
                <div className="chip-list">
                  {result.preferred_skills_display?.length ? result.preferred_skills_display.map((s) => (
                    <span key={s} className="badge badge-sky">{s}</span>
                  )) : <span className="text-sm text-muted">None detected</span>}
                </div>
              </div>

              {result.competencies?.length > 0 && (
                <div className="mb-3">
                  <div className="text-xs text-muted mb-1">Role Competencies</div>
                  <div className="chip-list">
                    {result.competencies.map((c) => (
                      <span key={c} className="badge badge-emerald">{c}</span>
                    ))}
                  </div>
                </div>
              )}

              {result.responsibilities?.length > 0 && (
                <div className="mb-3">
                  <div className="text-xs text-muted mb-1">Extracted Responsibilities</div>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
                    {result.responsibilities.map((r, i) => <li key={i} style={{ marginBottom: 4 }}>{r}</li>)}
                  </ul>
                </div>
              )}

              {result.keywords?.length > 0 && (
                <div>
                  <div className="text-xs text-muted mb-1">Important Keywords</div>
                  <div className="chip-list">
                    {result.keywords.map((k) => (
                      <span key={k} className="badge badge-slate">{k}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="card mb-4">
              <div className="empty-state" style={{ padding: '34px 16px' }}>
                <div className="empty-icon"><FileSearch size={22} /></div>
                <h3>Ready to analyze</h3>
                <p>Submit a job description to view structured skills, competencies, and requirements.</p>
              </div>
            </div>
          )}

          <div className="card">
            <h3 className="mb-3">Saved Jobs ({savedJobs.length})</h3>
            {savedJobs.length === 0 ? (
              <p className="text-sm text-muted">No saved job analyses yet.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {savedJobs.map((j) => (
                  <div
                    key={j.id}
                    className="flex-between"
                    style={{ padding: 11, border: '1px solid var(--border-subtle)', borderRadius: 10, cursor: 'pointer' }}
                    onClick={() => setResult(j)}
                  >
                    <div>
                      <strong>{j.job_title}</strong>
                      <div className="text-xs text-muted">{j.company} · {j.required_skills_display?.length || 0} req. skills</div>
                    </div>
                    <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                      <Link to={`/matching?jobId=${j.id}`} className="btn btn-secondary btn-sm">Match</Link>
                      <button
                        className="btn btn-ghost btn-sm"
                        style={{ color: 'var(--rose-600)' }}
                        onClick={() => setDeleteTarget(j)}
                        aria-label={`Delete ${j.job_title}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Job Analysis"
        message={`Delete "${deleteTarget?.job_title}"?`}
        confirmLabel="Delete"
        onConfirm={handleDeleteJob}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
