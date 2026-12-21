import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  GitCompare,
  RefreshCw,
  Trash2,
  Wand2,
} from 'lucide-react';
import { api } from '../api/client';
import ConfirmDialog from '../components/ConfirmDialog';
import { CardSkeleton } from '../components/Skeletons';
import { useToast } from '../context/ToastContext';

function FieldList({ items, emptyText = 'Not detected' }) {
  if (!items || items.length === 0) {
    return <span className="text-sm text-muted">{emptyText}</span>;
  }
  return (
    <ul style={{ margin: 0, paddingLeft: 18, color: 'var(--text-secondary)', fontSize: '0.89rem' }}>
      {items.map((item, idx) => (
        <li key={idx} style={{ marginBottom: 6 }}>
          {typeof item === 'string' ? item : item.raw}
        </li>
      ))}
    </ul>
  );
}

export default function ResumeAnalysisPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const replaceRef = useRef(null);

  const [resume, setResume] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [replacing, setReplacing] = useState(false);
  const [showDelete, setShowDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [atsAnalysis, setAtsAnalysis] = useState(null);
  const [atsJobDescription, setAtsJobDescription] = useState('');
  const [atsLoading, setAtsLoading] = useState(false);

  const analyzeAts = async (jobDescription = '') => {
    setAtsLoading(true);
    try {
      const result = await api.post('/resumes/ats-score', { resume_id: id, job_description: jobDescription });
      setAtsAnalysis(result.analysis);
    } catch (err) {
      toast.error(err.message || 'Could not calculate ATS compatibility.');
    } finally {
      setAtsLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const res = await api.get(`/resumes/${id}`);
        if (active) {
          setResume(res.resume);
          api.post('/resumes/ats-score', { resume_id: id }).then((data) => {
            if (active) setAtsAnalysis(data.analysis);
          }).catch(() => {});
        }
      } catch (err) {
        if (active) setError(err.message || 'Resume not found.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => { active = false; };
  }, [id]);

  const handleReplace = async (file) => {
    if (!file) return;
    setReplacing(true);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await api.upload(`/resumes/${id}/replace`, form, 'PUT');
      setResume(res.resume);
      toast.success('Resume replaced and re-analyzed.');
    } catch (err) {
      toast.error(err.message || 'Failed to replace resume.');
    } finally {
      setReplacing(false);
    }
  };

  const handleDelete = async () => {
    setDeleting(true);
    try {
      await api.del(`/resumes/${id}`);
      toast.success('Resume deleted.');
      navigate('/resumes');
    } catch (err) {
      toast.error(err.message || 'Failed to delete resume.');
    } finally {
      setDeleting(false);
    }
  };

  if (loading) return <CardSkeleton height={340} />;
  if (error || !resume) {
    return (
      <div className="card">
        <div className="alert alert-danger mb-3">
          <AlertCircle size={17} /> <span>{error || 'Resume not found.'}</span>
        </div>
        <Link to="/resumes" className="btn btn-secondary btn-sm">Back to Resumes</Link>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <Link to="/resumes" className="text-sm flex-center mb-2" style={{ color: 'var(--text-muted)' }}>
            <ArrowLeft size={14} /> Back to My Resumes
          </Link>
          <h1>{resume.filename}</h1>
          <p className="page-subtitle">
            {resume.word_count} words · Uploaded {resume.created_at ? new Date(resume.created_at).toLocaleString() : '—'}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <input
            ref={replaceRef}
            type="file"
            accept=".pdf,.docx,.txt"
            style={{ display: 'none' }}
            onChange={(e) => handleReplace(e.target.files?.[0])}
          />
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => replaceRef.current?.click()}
            disabled={replacing}
          >
            <RefreshCw size={14} /> {replacing ? 'Replacing…' : 'Replace File'}
          </button>
          <Link to={`/matching?resumeId=${resume.id}`} className="btn btn-primary btn-sm">
            <GitCompare size={14} /> Match With Job
          </Link>
          <Link to={`/improvement?resumeId=${resume.id}`} className="btn btn-secondary btn-sm">
            <Wand2 size={14} /> Improve
          </Link>
          <button
            className="btn btn-ghost btn-sm"
            style={{ color: 'var(--rose-600)' }}
            onClick={() => setShowDelete(true)}
          >
            <Trash2 size={15} />
          </button>
        </div>
      </div>

      {resume.extraction_warnings?.length > 0 && (
        <div className="alert alert-warning mb-4">
          <AlertCircle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>{resume.extraction_warnings.join(' ')}</div>
        </div>
      )}

      <section className="card mb-4">
        <div className="flex-between" style={{ alignItems: 'flex-start', gap: 16 }}>
          <div><h3>ATS compatibility estimate</h3><p className="text-sm mt-1">A transparent document quality heuristic; it is not a score from a specific ATS vendor.</p></div>
          {atsAnalysis ? <div className="score-pill"><strong>{atsAnalysis.ats_score}</strong><small>out of 100</small></div> : <span className="text-sm text-muted">Analyzing…</span>}
        </div>
        {atsAnalysis && <><div className="grid-3 mt-3">{Object.entries(atsAnalysis.score_breakdown).filter(([, value]) => value !== null).map(([key, value]) => <div key={key}><div className="text-xs text-muted">{key.replaceAll('_', ' ')}</div><strong>{value}%</strong></div>)}</div>{atsAnalysis.matched_job_keywords?.length > 0 && <p className="text-sm mt-3">Detected job skills: {atsAnalysis.matched_job_keywords.join(', ')}</p>}{atsAnalysis.missing_job_keywords?.length > 0 && <p className="text-sm mt-2">Potential keyword gaps: {atsAnalysis.missing_job_keywords.join(', ')}</p>}<ul className="mt-3">{atsAnalysis.recommendations.map((item) => <li className="text-sm mb-1" key={item}>{item}</li>)}</ul><div className="form-group mt-3"><label className="form-label" htmlFor="ats-job-description">Check against a specific job description</label><textarea id="ats-job-description" className="input" rows={3} value={atsJobDescription} onChange={(e) => setAtsJobDescription(e.target.value)} placeholder="Paste job requirements to include required skill coverage." /><button type="button" className="btn btn-secondary btn-sm mt-2" disabled={atsLoading || atsJobDescription.trim().length < 20} onClick={() => analyzeAts(atsJobDescription)}>{atsLoading ? 'Rechecking…' : 'Recheck ATS estimate'}</button></div></>}
      </section>

      {/* Contact & Overview */}
      <div className="card mb-4">
        <h3 className="mb-3">Candidate Details</h3>
        <div className="grid-3">
          <div>
            <div className="text-xs text-muted">Full Name</div>
            <strong>{resume.full_name || 'Not detected'}</strong>
          </div>
          <div>
            <div className="text-xs text-muted">Email Address</div>
            <strong>{resume.email?.length ? resume.email.join(', ') : 'Not detected'}</strong>
          </div>
          <div>
            <div className="text-xs text-muted">Phone Number</div>
            <strong>{resume.phone?.length ? resume.phone.join(', ') : 'Not detected'}</strong>
          </div>
        </div>
        {resume.links?.length > 0 && (
          <div className="mt-3">
            <div className="text-xs text-muted mb-1">Detected Links</div>
            <div className="chip-list">
              {resume.links.map((lk) => (
                <span key={lk} className="badge badge-slate">{lk}</span>
              ))}
            </div>
          </div>
        )}
        {resume.summary && (
          <div className="mt-3">
            <div className="text-xs text-muted mb-1">Detected Summary / Objective</div>
            <p className="text-sm">{resume.summary}</p>
          </div>
        )}
      </div>

      {/* Categorized Skills */}
      <div className="grid-2 mb-4">
        <div className="card">
          <h3 className="mb-3">Core Technical Breakdown</h3>
          <div className="form-group">
            <div className="text-xs text-muted">Programming Languages</div>
            <div className="chip-list">
              {resume.programming_languages?.length ? resume.programming_languages.map((s) => (
                <span key={s} className="badge badge-indigo">{s}</span>
              )) : <span className="text-sm text-muted">Not detected</span>}
            </div>
          </div>
          <div className="form-group">
            <div className="text-xs text-muted">Frameworks &amp; Libraries</div>
            <div className="chip-list">
              {resume.frameworks_and_libraries?.length ? resume.frameworks_and_libraries.map((s) => (
                <span key={s} className="badge badge-sky">{s}</span>
              )) : <span className="text-sm text-muted">Not detected</span>}
            </div>
          </div>
          <div className="form-group">
            <div className="text-xs text-muted">Databases</div>
            <div className="chip-list">
              {resume.databases?.length ? resume.databases.map((s) => (
                <span key={s} className="badge badge-emerald">{s}</span>
              )) : <span className="text-sm text-muted">Not detected</span>}
            </div>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <div className="text-xs text-muted">Cloud &amp; Tools</div>
            <div className="chip-list">
              {resume.cloud_and_tools?.length ? resume.cloud_and_tools.map((s) => (
                <span key={s} className="badge badge-amber">{s}</span>
              )) : <span className="text-sm text-muted">Not detected</span>}
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="mb-3">All Extracted Skills ({resume.technical_skills?.length || 0})</h3>
          {Object.keys(resume.recruitment_skill_categories || {}).length > 0 ? (
            Object.entries(resume.recruitment_skill_categories).map(([cat, list]) => (
              <div key={cat} className="mb-3">
                <div className="text-xs text-muted mb-1">{cat}</div>
                <div className="chip-list">
                  {list.map((s) => (
                    <span key={s} className="badge badge-slate">{s}</span>
                  ))}
                </div>
              </div>
            ))
          ) : (
            <p className="text-sm text-muted">Not detected</p>
          )}
          <p className="text-xs text-muted mt-3">{resume.detection_note}</p>
        </div>
      </div>

      {/* Experience / Education / Projects / Certs */}
      <div className="grid-2 mb-4">
        <div className="card">
          <h3 className="mb-2">Education</h3>
          <FieldList items={resume.education} />

          <h3 className="mt-4 mb-2">Certifications</h3>
          <FieldList items={resume.certifications} />
        </div>

        <div className="card">
          <div className="flex-between mb-2">
            <h3>Work Experience</h3>
            <span className="badge badge-slate">
              {resume.experience_info?.stated_years !== null && resume.experience_info?.stated_years !== undefined
                ? `~${resume.experience_info.stated_years} yr(s)`
                : resume.experience_info?.is_fresher
                ? 'Fresher'
                : 'Years not detected'}
            </span>
          </div>
          <FieldList items={resume.work_experience} />

          <h3 className="mt-4 mb-2">Internships</h3>
          <FieldList items={resume.internships} />

          <h3 className="mt-4 mb-2">Projects</h3>
          <FieldList items={resume.projects} />
        </div>
      </div>

      {/* Raw Preview */}
      <div className="card">
        <h3 className="mb-3">Extracted Text Preview</h3>
        <div className="preview-box">{resume.resume_text}</div>
      </div>

      <ConfirmDialog
        open={showDelete}
        title="Delete Resume"
        message={`Permanently delete "${resume.filename}" and remove the uploaded file?`}
        confirmLabel="Delete"
        busy={deleting}
        onConfirm={handleDelete}
        onCancel={() => setShowDelete(false)}
      />
    </div>
  );
}
