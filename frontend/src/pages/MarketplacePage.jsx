import React, { useEffect, useState } from 'react';
import { Bookmark, BriefcaseBusiness, MapPin, Search, Send, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';

export default function MarketplacePage() {
  const toast = useToast();
  const [resumes, setResumes] = useState([]);
  const [resumeId, setResumeId] = useState('');
  const [jobs, setJobs] = useState([]);
  const [search, setSearch] = useState('');
  const [location, setLocation] = useState('');
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    api.get('/resumes?limit=100').then((data) => {
      const items = data.items || [];
      setResumes(items);
      if (items[0]) setResumeId(items[0].id);
    }).catch((err) => toast.error(err.message || 'Could not load resumes.'));
  }, []);

  useEffect(() => {
    let active = true;
    setBusy(true);
    const params = new URLSearchParams({ search, location, limit: '60' });
    if (resumeId) params.set('resume_id', resumeId);
    api.get(`/marketplace/jobs?${params}`).then((data) => {
      if (active) setJobs(data.items || []);
    }).catch((err) => {
      if (active) toast.error(err.message || 'Could not load posted jobs.');
    }).finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [resumeId, search, location]);

  const saveJob = async (job) => {
    try {
      if (job.saved) await api.del(`/marketplace/jobs/${job.id}/save`);
      else await api.put(`/marketplace/jobs/${job.id}/save`);
      setJobs((items) => items.map((item) => item.id === job.id ? { ...item, saved: !job.saved } : item));
    } catch (err) { toast.error(err.message || 'Could not update saved job.'); }
  };

  const apply = async (job) => {
    if (!resumeId) { toast.error('Upload a resume before applying.'); return; }
    try {
      await api.post(`/marketplace/jobs/${job.id}/apply`, { resume_id: resumeId, cover_note: '' });
      setJobs((items) => items.map((item) => item.id === job.id ? { ...item, applied: true } : item));
      toast.success('Application submitted.');
    } catch (err) { toast.error(err.message || 'Could not submit application.'); }
  };

  return <div>
    <div className="page-header"><div><h1>Job Marketplace</h1><p className="page-subtitle">Published openings from recruiter accounts. Recommendations use the selected resume.</p></div></div>
    <div className="card mb-4">
      <div className="form-row">
        <div className="form-group"><label className="form-label">Search roles</label><div className="input-with-icon"><Search size={16} /><input className="input" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Title, company, or skills" /></div></div>
        <div className="form-group"><label className="form-label">Location</label><input className="input" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="City or region" /></div>
        <div className="form-group"><label className="form-label">Match with resume</label><select className="input" value={resumeId} onChange={(e) => setResumeId(e.target.value)}><option value="">Browse without a resume</option>{resumes.map((resume) => <option key={resume.id} value={resume.id}>{resume.filename}</option>)}</select></div>
      </div>
    </div>
    {busy ? <div className="card">Loading published jobs…</div> : jobs.length === 0 ? <div className="card empty-state"><BriefcaseBusiness size={28} /><h3>No published jobs match this search</h3><p>Recruiter postings will appear here when they are published.</p></div> : <div className="grid-2">
      {jobs.map((job) => <article className="card" key={job.id}>
        <div className="flex-between" style={{ alignItems: 'flex-start', gap: 16 }}><div><h2>{job.job_title}</h2><p className="mt-2">{job.company}</p></div>{job.match && <div className="score-pill"><strong>{job.match.score}%</strong><small>resume match</small></div>}</div>
        <div className="chip-list mt-3"><span className="badge badge-slate">{job.employment_type}</span>{job.is_remote && <span className="badge badge-indigo">Remote</span>}<span className="badge badge-slate"><MapPin size={12} /> {job.location || 'Location flexible'}</span>{job.salary_range && <span className="badge badge-amber">{job.salary_range}</span>}</div>
        <p className="mt-3" style={{ whiteSpace: 'pre-wrap' }}>{job.job_description.slice(0, 330)}{job.job_description.length > 330 ? '…' : ''}</p>
        {job.match && <div className="card mt-3" style={{ padding: 14 }}><div className="flex-between"><strong><Sparkles size={14} /> Why it matches</strong><span className="text-xs text-muted">Decision support only</span></div><p className="text-sm mt-2">Matching skills: {job.match.matched_skills?.join(', ') || 'No direct skill matches detected.'}</p>{job.match.missing_skills?.length > 0 && <p className="text-sm mt-2">Potential gaps: {job.match.missing_skills.join(', ')}</p>}</div>}
        <div className="flex-between mt-3"><button className="btn btn-secondary btn-sm" onClick={() => saveJob(job)}><Bookmark size={15} /> {job.saved ? 'Saved' : 'Save job'}</button><button className="btn btn-primary btn-sm" disabled={job.applied} onClick={() => apply(job)}><Send size={15} /> {job.applied ? 'Applied' : 'Apply with resume'}</button></div>
      </article>)}
    </div>}
  </div>;
}
