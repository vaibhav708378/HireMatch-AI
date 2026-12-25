import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  Briefcase,
  Download,
  GitCompare,
  Info,
  Target,
  Trash2,
} from 'lucide-react';
import { api } from '../api/client';
import ConfirmDialog from '../components/ConfirmDialog';
import ScoreRing from '../components/ScoreRing';
import { useToast } from '../context/ToastContext';

export default function MatchingPage() {
  const [params] = useSearchParams();
  const toast = useToast();

  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  const [resumeId, setResumeId] = useState(params.get('resumeId') || '');
  const [mode, setMode] = useState(params.get('jobId') ? 'saved' : 'inline');
  const [jobId, setJobId] = useState(params.get('jobId') || '');
  const [inlineJob, setInlineJob] = useState({
    job_title: '',
    company: '',
    location: '',
    experience_required: '',
    job_description: '',
  });
  const [weights, setWeights] = useState({
    skills: 40,
    semantic: 30,
    experience: 20,
    education: 10,
  });
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);

  const loadData = async () => {
    setLoading(true);
    try {
      const [rRes, jRes, hRes, pRes] = await Promise.all([
        api.get('/resumes?limit=50'),
        api.get('/jobs?limit=50'),
        api.get('/matching/history?limit=30'),
        api.get('/profile'),
      ]);
      const rItems = rRes.items || [];
      const jItems = jRes.items || [];
      setResumes(rItems);
      setJobs(jItems);
      setHistory(hRes.items || []);

      if (!resumeId && rItems.length > 0) setResumeId(rItems[0].id);
      if (jItems.length > 0 && !jobId) {
        setJobId(jItems[0].id);
        if (!params.get('jobId')) setMode('saved');
      }
      if (pRes?.profile?.scoring_weights) {
        setWeights(pRes.profile.scoring_weights);
      }
    } catch (err) {
      setError(err.message || 'Failed to load resumes or jobs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRunMatch = async (e) => {
    e.preventDefault();
    setError('');
    if (!resumeId) {
      setError('Please upload and select a resume first.');
      return;
    }

    const payload = { resume_id: resumeId, weights };
    if (mode === 'saved') {
      if (!jobId) {
        setError('Please select a saved job or switch to Paste New Job.');
        return;
      }
      payload.job_id = jobId;
    } else {
      if (inlineJob.job_description.trim().length < 20) {
        setError('Please paste a complete job description (at least 20 characters).');
        return;
      }
      Object.assign(payload, inlineJob);
    }

    setRunning(true);
    try {
      const res = await api.post('/matching/analyze', payload);
      setResult(res.analysis);
      toast.success('Match analysis completed!');
      const hRes = await api.get('/matching/history?limit=30');
      setHistory(hRes.items || []);
      if (mode === 'inline') {
        const jRes = await api.get('/jobs?limit=50');
        setJobs(jRes.items || []);
      }
    } catch (err) {
      setError(err.message || 'Match analysis failed.');
    } finally {
      setRunning(false);
    }
  };

  const handleExport = async (analysisId, format = 'md') => {
    try {
      const endpoint = format === 'pdf' ? `/matching/${analysisId}/report.pdf` : `/matching/${analysisId}/report`;
      const resp = await api.download(endpoint);
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `hirematch-report-${analysisId}.${format}`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success(`${format.toUpperCase()} report downloaded.`);
    } catch (err) {
      toast.error(err.message || 'Export failed.');
    }
  };

  const handleSaveTracker = async (analysis) => {
    try {
      await api.post('/applications', {
        job_id: analysis.job_id,
        analysis_id: analysis.id,
        company: analysis.company !== 'Not specified' ? analysis.company : 'Target Company',
        job_title: analysis.job_title,
        location: analysis.location !== 'Not specified' ? analysis.location : '',
        status: 'Interested',
        match_score: analysis.overall_match_score,
      });
      toast.success('Added to Application Tracker.');
    } catch (err) {
      toast.error(err.message || 'Could not add application.');
    }
  };

  const handleDeleteHistory = async () => {
    if (!deleteTarget) return;
    try {
      await api.del(`/matching/${deleteTarget.id}`);
      setHistory((prev) => prev.filter((h) => h.id !== deleteTarget.id));
      if (result?.id === deleteTarget.id) setResult(null);
      toast.success('Analysis deleted.');
    } catch (err) {
      toast.error(err.message || 'Failed to delete analysis.');
    } finally {
      setDeleteTarget(null);
    }
  };

  const weightTotal =
    Number(weights.skills) +
    Number(weights.semantic) +
    Number(weights.experience) +
    Number(weights.education);

  const barColor = (score) =>
    score >= 80 ? 'emerald' : score >= 60 ? 'indigo' : score >= 40 ? 'amber' : 'rose';

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Match Results</h1>
          <p className="page-subtitle">
            Calculate explainable 0–100 compatibility using real extracted skills, TF-IDF, semantic NLP, experience, and education.
          </p>
        </div>
      </div>

      {!loading && resumes.length === 0 && (
        <div className="alert alert-warning mb-4">
          <AlertCircle size={17} />
          <span>
            You haven&apos;t uploaded a resume yet. <Link to="/resumes/upload"><strong>Upload a resume first</strong></Link> to run match analyses.
          </span>
        </div>
      )}

      <div className="grid-2 mb-4" style={{ alignItems: 'start' }}>
        <div className="card">
          <h3 className="mb-3">Configure Match</h3>
          {error && (
            <div className="alert alert-danger mb-3" role="alert">
              <AlertCircle size={17} /> <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleRunMatch}>
            <div className="form-group">
              <label className="form-label" htmlFor="match-resume">Select Resume</label>
              <select
                id="match-resume"
                className="select"
                value={resumeId}
                onChange={(e) => setResumeId(e.target.value)}
                required
              >
                <option value="">— Choose a resume —</option>
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.filename} ({r.technical_skills?.length || 0} skills)
                  </option>
                ))}
              </select>
            </div>

            <div className="tabs mb-3">
              <button
                type="button"
                className={`tab-btn ${mode === 'saved' ? 'active' : ''}`}
                onClick={() => setMode('saved')}
              >
                Saved Job ({jobs.length})
              </button>
              <button
                type="button"
                className={`tab-btn ${mode === 'inline' ? 'active' : ''}`}
                onClick={() => setMode('inline')}
              >
                Paste New Job
              </button>
            </div>

            {mode === 'saved' ? (
              <div className="form-group">
                <label className="form-label" htmlFor="match-job">Select Analyzed Job</label>
                <select
                  id="match-job"
                  className="select"
                  value={jobId}
                  onChange={(e) => setJobId(e.target.value)}
                >
                  <option value="">— Choose a job —</option>
                  {jobs.map((j) => (
                    <option key={j.id} value={j.id}>
                      {j.job_title} — {j.company}
                    </option>
                  ))}
                </select>
              </div>
            ) : (
              <div>
                <div className="form-row">
                  <div className="form-group">
                    <label className="form-label" htmlFor="m-jtitle">Job title</label>
                    <input
                      id="m-jtitle"
                      className="input"
                      placeholder="e.g. Data Scientist"
                      value={inlineJob.job_title}
                      onChange={(e) => setInlineJob({ ...inlineJob, job_title: e.target.value })}
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label" htmlFor="m-jcomp">Company</label>
                    <input
                      id="m-jcomp"
                      className="input"
                      placeholder="Company name"
                      value={inlineJob.company}
                      onChange={(e) => setInlineJob({ ...inlineJob, company: e.target.value })}
                    />
                  </div>
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="m-jdesc">Job description *</label>
                  <textarea
                    id="m-jdesc"
                    className="textarea"
                    placeholder="Paste job description here..."
                    value={inlineJob.job_description}
                    onChange={(e) => setInlineJob({ ...inlineJob, job_description: e.target.value })}
                  />
                </div>
              </div>
            )}

            <div className="mt-3 mb-3" style={{ padding: 14, background: 'var(--bg-page)', borderRadius: 12 }}>
              <div className="flex-between mb-2">
                <strong className="text-sm">Scoring Weights</strong>
                <span className="text-xs text-muted">
                  Raw sum: {Math.round(weightTotal)}% (auto-normalized to 100%)
                </span>
              </div>
              {[
                { key: 'skills', label: 'Technical Skill Alignment' },
                { key: 'semantic', label: 'Semantic & TF-IDF Similarity' },
                { key: 'experience', label: 'Relevant Experience' },
                { key: 'education', label: 'Education Alignment' },
              ].map((item) => (
                <div key={item.key} className="mb-2">
                  <div className="flex-between text-xs">
                    <span>{item.label}</span>
                    <span className="mono">{weights[item.key]}%</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="100"
                    value={weights[item.key]}
                    onChange={(e) =>
                      setWeights({ ...weights, [item.key]: Number(e.target.value) })
                    }
                    style={{ width: '100%' }}
                  />
                </div>
              ))}
            </div>

            <button
              type="submit"
              className="btn btn-primary btn-block"
              disabled={running || resumes.length === 0}
            >
              <GitCompare size={16} /> {running ? 'Computing Match…' : 'Run Explainable Match'}
            </button>
          </form>
        </div>

        {/* Result Panel */}
        <div>
          {result ? (
            <div className="card">
              <div className="card-header">
                <div>
                  <h3>{result.job_title}</h3>
                  <p className="text-xs text-muted">
                    {result.company} · vs {result.resume_filename}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button className="btn btn-secondary btn-sm" onClick={() => handleExport(result.id, 'pdf')}>
                    <Download size={14} /> PDF report
                  </button>
                  <button className="btn btn-ghost btn-sm" onClick={() => handleExport(result.id, 'md')}>
                    Markdown
                  </button>
                  <button className="btn btn-secondary btn-sm" onClick={() => handleSaveTracker(result)}>
                    <Briefcase size={14} /> Track
                  </button>
                  <Link to={`/skill-gaps/${result.id}`} className="btn btn-primary btn-sm">
                    <Target size={14} /> Skill Gaps
                  </Link>
                </div>
              </div>

              <div className="flex flex-wrap" style={{ alignItems: 'center', gap: 22, marginBottom: 18 }}>
                <ScoreRing score={result.overall_match_score} label="Overall" />
                <div style={{ flex: 1, minWidth: 210 }}>
                  <span className={`badge ${result.overall_match_score >= 80 ? 'badge-emerald' : result.overall_match_score >= 60 ? 'badge-indigo' : 'badge-amber'}`}>
                    {result.alignment_band}
                  </span>
                  <div className="mt-2 text-xs text-muted">Calculation Formula</div>
                  <div className="mono text-xs mt-1" style={{ background: 'var(--bg-surface-subtle)', padding: '7px 10px', borderRadius: 8 }}>
                    {result.calculation_formula}
                  </div>
                </div>
              </div>

              {/* 4 Factor Breakdown */}
              {[
                {
                  label: `Skill Match Coverage (${result.skill_match_percentage}% exact)`,
                  score: result.skill_alignment_score,
                  weight: result.weights_used?.skills,
                  note: result.skill_analysis?.explanation,
                },
                {
                  label: `Semantic Similarity (TF-IDF: ${result.text_similarity_score}%)`,
                  score: result.semantic_similarity_score,
                  weight: result.weights_used?.semantic,
                  note: result.semantic_analysis?.explanation,
                },
                {
                  label: 'Experience Alignment',
                  score: result.experience_alignment_score,
                  weight: result.weights_used?.experience,
                  note: result.experience_analysis?.explanation,
                },
                {
                  label: 'Education Alignment',
                  score: result.education_alignment_score,
                  weight: result.weights_used?.education,
                  note: result.education_analysis?.explanation,
                },
              ].map((factor) => (
                <div key={factor.label} className="mb-3">
                  <div className="flex-between text-sm" style={{ marginBottom: 5 }}>
                    <strong>{factor.label}</strong>
                    <span className="mono">{factor.score}% <span className="text-muted">(w:{factor.weight}%)</span></span>
                  </div>
                  <div className="progress-track">
                    <div
                      className={`progress-fill ${barColor(factor.score)}`}
                      style={{ width: `${Math.min(100, Math.max(0, factor.score))}%` }}
                    />
                  </div>
                  <div className="text-xs text-muted mt-1">{factor.note}</div>
                </div>
              ))}

              <div className="grid-2 mt-4" style={{ gap: 14 }}>
                <div>
                  <div className="text-xs text-muted mb-1">Matched Skills ({result.matched_skills?.length || 0})</div>
                  <div className="chip-list">
                    {result.matched_skills?.length ? result.matched_skills.map((s) => (
                      <span key={s} className="badge badge-emerald">{s}</span>
                    )) : <span className="text-xs text-muted">None</span>}
                  </div>
                </div>
                <div>
                  <div className="text-xs text-muted mb-1">Missing Required ({result.missing_skills?.length || 0})</div>
                  <div className="chip-list">
                    {result.missing_skills?.length ? result.missing_skills.map((s) => (
                      <span key={s} className="badge badge-rose">{s}</span>
                    )) : <span className="text-xs text-muted">None!</span>}
                  </div>
                </div>
              </div>

              {result.related_skills?.length > 0 && (
                <div className="mt-3">
                  <div className="text-xs text-muted mb-1">Related / Transferable Skills</div>
                  <div className="chip-list">
                    {result.related_skills.map((rel) => (
                      <span key={rel.missing_skill} className="badge badge-amber">
                        {rel.missing_skill} ← {rel.related_candidate_skills.join(', ')}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {result.compatibility_explanation?.explanation && (
                <div className="card mt-3" style={{ padding: 14 }}>
                  <strong className="text-sm">Compatibility explanation</strong>
                  <p className="text-sm mt-2">{result.compatibility_explanation.explanation}</p>
                  <p className="text-xs text-muted mt-1">{result.compatibility_explanation.notice}</p>
                </div>
              )}

              <div className="alert alert-info mt-4 text-xs">
                <Info size={15} style={{ flexShrink: 0, marginTop: 2 }} />
                <span>{result.disclaimer}</span>
              </div>
            </div>
          ) : (
            <div className="card">
              <div className="empty-state">
                <div className="empty-icon"><GitCompare size={24} /></div>
                <h3>No match selected</h3>
                <p>Run a new compatibility check or select any past record from your history below.</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* History */}
      <div className="card">
        <h3 className="mb-3">Match History ({history.length})</h3>
        {history.length === 0 ? (
          <p className="text-sm text-muted">No match analyses saved yet.</p>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Role / Company</th>
                  <th>Resume</th>
                  <th>Overall</th>
                  <th>Skills</th>
                  <th>Semantic</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id}>
                    <td>
                      <strong>{h.job_title}</strong>
                      <div className="text-xs text-muted">{h.company}</div>
                    </td>
                    <td className="text-sm">{h.resume_filename}</td>
                    <td>
                      <span className={`badge ${h.overall_match_score >= 70 ? 'badge-emerald' : h.overall_match_score >= 45 ? 'badge-amber' : 'badge-rose'}`}>
                        {h.overall_match_score}%
                      </span>
                    </td>
                    <td className="text-sm">{h.skill_match_percentage}%</td>
                    <td className="text-sm">{h.semantic_similarity_score}%</td>
                    <td style={{ textAlign: 'right' }}>
                      <div className="flex" style={{ justifyContent: 'flex-end', gap: 6 }}>
                        <button className="btn btn-secondary btn-sm" onClick={() => setResult(h)}>
                          View
                        </button>
                        <Link to={`/skill-gaps/${h.id}`} className="btn btn-secondary btn-sm">
                          Gaps
                        </Link>
                        <button
                          className="btn btn-ghost btn-sm"
                          style={{ color: 'var(--rose-600)' }}
                          onClick={() => setDeleteTarget(h)}
                          aria-label="Delete analysis"
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Match Analysis"
        message={`Delete match analysis for "${deleteTarget?.job_title}"?`}
        confirmLabel="Delete"
        onConfirm={handleDeleteHistory}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
