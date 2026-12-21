import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  Check,
  Copy,
  Info,
  Sparkles,
  Wand2,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';

const SUMMARY_MODES = [
  { key: 'general', label: 'General' },
  { key: 'job_specific', label: 'Job-Specific' },
  { key: 'short', label: 'Short' },
  { key: 'detailed', label: 'Detailed' },
];

export default function ImprovementPage() {
  const [params] = useSearchParams();
  const toast = useToast();

  const [resumes, setResumes] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [resumeId, setResumeId] = useState(params.get('resumeId') || '');
  const [jobId, setJobId] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [report, setReport] = useState(null);
  const [decisionMap, setDecisionMap] = useState({});

  const [summaryType, setSummaryType] = useState('general');
  const [summaryResult, setSummaryResult] = useState(null);
  const [genLoading, setGenLoading] = useState(false);

  useEffect(() => {
    async function loadLists() {
      try {
        const [rRes, jRes] = await Promise.all([
          api.get('/resumes?limit=50'),
          api.get('/jobs?limit=50'),
        ]);
        const rItems = rRes.items || [];
        setResumes(rItems);
        setJobs(jRes.items || []);
        if (!resumeId && rItems.length > 0) setResumeId(rItems[0].id);
      } catch {
        // quiet
      }
    }
    loadLists();
  }, []);

  const handleAnalyze = async () => {
    if (!resumeId) {
      setError('Select a resume to audit.');
      return;
    }
    setError('');
    setLoading(true);
    setDecisionMap({});
    try {
      const res = await api.post('/resume/improve', {
        resume_id: resumeId,
        job_id: jobId || null,
      });
      setReport(res.improvement);
      toast.success('Resume quality audit ready.');
    } catch (err) {
      setError(err.message || 'Unable to analyze resume improvements.');
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateSummary = async (mode = summaryType) => {
    if (!resumeId) {
      setError('Select a resume first.');
      return;
    }
    setSummaryType(mode);
    setGenLoading(true);
    setError('');
    try {
      const res = await api.post('/resume/generate-summary', {
        resume_id: resumeId,
        job_id: jobId || null,
        summary_type: mode,
      });
      setSummaryResult(res.result);
    } catch (err) {
      setError(err.message || 'Failed to generate summary.');
    } finally {
      setGenLoading(false);
    }
  };

  const copyText = (text) => {
    navigator.clipboard?.writeText(text);
    toast.success('Copied to clipboard.');
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Resume Improvement &amp; Summary Generator</h1>
          <p className="page-subtitle">
            Review factual action-verb suggestions, missing sections, clarity checks, and tailored professional summaries.
          </p>
        </div>
      </div>

      {resumes.length === 0 && (
        <div className="alert alert-warning mb-4">
          <AlertCircle size={17} />
          <span>Please <Link to="/resumes/upload"><strong>upload a resume</strong></Link> to get improvement suggestions.</span>
        </div>
      )}

      <div className="card mb-4">
        <div className="form-row" style={{ alignItems: 'end' }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="imp-resume">Resume</label>
            <select id="imp-resume" className="select" value={resumeId} onChange={(e) => setResumeId(e.target.value)}>
              <option value="">— Select resume —</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>{r.filename}</option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="imp-job">Target Job (optional)</label>
            <select id="imp-job" className="select" value={jobId} onChange={(e) => setJobId(e.target.value)}>
              <option value="">General resume audit (no specific job)</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>{j.job_title} — {j.company}</option>
              ))}
            </select>
          </div>
        </div>
        <div className="flex flex-wrap gap-2 mt-4">
          <button className="btn btn-primary" onClick={handleAnalyze} disabled={loading || !resumeId}>
            <Wand2 size={16} /> {loading ? 'Analyzing…' : 'Audit Resume Quality'}
          </button>
          <button className="btn btn-secondary" onClick={() => handleGenerateSummary(summaryType)} disabled={genLoading || !resumeId}>
            <Sparkles size={16} /> {genLoading ? 'Generating…' : 'Generate Professional Summary'}
          </button>
        </div>
        {error && (
          <div className="alert alert-danger mt-3" role="alert">
            <AlertCircle size={17} /> <span>{error}</span>
          </div>
        )}
      </div>

      {/* Professional Summary Generator */}
      <div className="card mb-4">
        <div className="card-header">
          <div>
            <h3>AI Professional Summary Generator</h3>
            <p className="text-xs text-muted mt-1">
              Strictly grounded in extracted resume data.
              {summaryResult && (
                <> · Mode: <span className="mono">{summaryResult.generation_mode}</span></>
              )}
            </p>
          </div>
          <div className="tabs">
            {SUMMARY_MODES.map((m) => (
              <button
                key={m.key}
                className={`tab-btn ${summaryType === m.key ? 'active' : ''}`}
                onClick={() => {
                  setSummaryType(m.key);
                  if (summaryResult?.variants?.[m.key]) {
                    setSummaryResult({
                      ...summaryResult,
                      summary_type: m.key,
                      summary: summaryResult.variants[m.key],
                    });
                  } else if (resumeId) {
                    handleGenerateSummary(m.key);
                  }
                }}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        {summaryResult ? (
          <div>
            <div style={{ background: 'var(--bg-surface-subtle)', border: '1px solid var(--border-subtle)', borderRadius: 12, padding: 16, fontSize: '0.95rem', lineHeight: 1.65 }}>
              {summaryResult.summary}
            </div>
            <div className="flex-between flex-wrap gap-2 mt-3">
              <span className="text-xs text-muted flex-center">
                <Info size={14} /> {summaryResult.factuality_notice}
              </span>
              <button className="btn btn-secondary btn-sm" onClick={() => copyText(summaryResult.summary)}>
                <Copy size={14} /> Copy Summary
              </button>
            </div>
          </div>
        ) : (
          <p className="text-sm text-muted">
            Click <strong>Generate Professional Summary</strong> to create General, Job-Specific, Short, and Detailed summaries from your real resume data.
          </p>
        )}
      </div>

      {/* Audit Results */}
      {report && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3>Quality Audit Results</h3>
              <p className="text-xs text-muted mt-1">{report.word_count} words · {report.suggestions?.length || 0} suggestion(s)</p>
            </div>
            <span className={`badge ${report.quality_score >= 80 ? 'badge-emerald' : report.quality_score >= 60 ? 'badge-amber' : 'badge-rose'}`} style={{ fontSize: '0.92rem', padding: '7px 14px' }}>
              Quality Score: {report.quality_score}/100
            </span>
          </div>

          <div className="alert alert-info mb-4 text-xs">
            <Info size={15} style={{ flexShrink: 0, marginTop: 2 }} />
            <span>{report.factuality_notice}</span>
          </div>

          {report.missing_sections?.length > 0 && (
            <div className="mb-4">
              <div className="text-xs text-muted mb-1">Missing Recommended Sections</div>
              <div className="chip-list">
                {report.missing_sections.map((s) => (
                  <span key={s} className="badge badge-amber">{s}</span>
                ))}
              </div>
            </div>
          )}

          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {report.suggestions?.map((sug) => {
              const decision = decisionMap[sug.id];
              return (
                <div
                  key={sug.id}
                  style={{
                    border: `1px solid ${decision === 'accepted' ? 'var(--color-brown-hover)' : 'var(--border-subtle)'}`,
                    background: decision === 'accepted' ? 'rgba(176,141,105,.12)' : decision === 'dismissed' ? 'var(--bg-surface-subtle)' : 'var(--bg-surface)',
                    opacity: decision === 'dismissed' ? 0.65 : 1,
                    borderRadius: 12,
                    padding: 15,
                  }}
                >
                  <div className="flex-between flex-wrap gap-2 mb-2">
                    <div className="flex-center gap-2">
                      <span className={`badge ${sug.severity === 'high' ? 'badge-rose' : sug.severity === 'medium' ? 'badge-amber' : 'badge-slate'}`}>
                        {sug.category}
                      </span>
                      <strong>{sug.title}</strong>
                    </div>
                    <div className="flex gap-2">
                      <button
                        className={`btn btn-sm ${decision === 'accepted' ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setDecisionMap({ ...decisionMap, [sug.id]: 'accepted' })}
                      >
                        <Check size={14} /> {decision === 'accepted' ? 'Accepted' : 'Keep'}
                      </button>
                      <button
                        className="btn btn-ghost btn-sm"
                        onClick={() => setDecisionMap({ ...decisionMap, [sug.id]: 'dismissed' })}
                      >
                        <X size={14} /> Dismiss
                      </button>
                    </div>
                  </div>
                  {sug.original && (
                    <div className="text-xs mb-2" style={{ color: 'var(--text-secondary)', background: 'var(--bg-surface-subtle)', padding: '7px 10px', borderRadius: 7 }}>
                      <strong>Original:</strong> {sug.original}
                    </div>
                  )}
                  <p className="text-sm" style={{ color: 'var(--text-primary)' }}>
                    <strong>Suggestion:</strong> {sug.suggestion}
                  </p>
                  <p className="text-xs text-muted mt-1">{sug.reason}</p>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
