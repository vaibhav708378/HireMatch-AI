import React, { useEffect, useState } from 'react';
import { Copy, Download, FileSignature, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';

export default function CoverLetterPage() {
  const toast = useToast();
  const [resumes, setResumes] = useState([]);
  const [form, setForm] = useState({ resume_id: '', job_title: '', company: '', job_description: '' });
  const [letter, setLetter] = useState('');
  const [mode, setMode] = useState('');
  const [loading, setLoading] = useState(false);
  useEffect(() => { api.get('/resumes?limit=100').then((data) => { const items = data.items || []; setResumes(items); if (items[0]) setForm((f) => ({ ...f, resume_id: items[0].id })); }).catch((err) => toast.error(err.message)); }, []);
  const generate = async (event) => {
    event.preventDefault(); setLoading(true);
    try { const result = await api.post('/career/cover-letter', form); setLetter(result.letter); setMode(result.generation_mode); toast.success('Cover letter draft generated.'); }
    catch (err) { toast.error(err.message || 'Could not generate a cover letter.'); }
    finally { setLoading(false); }
  };
  const copy = async () => { try { await navigator.clipboard.writeText(letter); toast.success('Copied to clipboard.'); } catch { toast.error('Clipboard access is unavailable.'); } };
  const download = () => { const url = URL.createObjectURL(new Blob([letter], { type: 'text/plain;charset=utf-8' })); const link = document.createElement('a'); link.href = url; link.download = 'hirematch-cover-letter.txt'; link.click(); URL.revokeObjectURL(url); };
  return <div>
    <div className="page-header"><div><h1>Cover Letter Studio</h1><p className="page-subtitle">Drafts use resume facts and job details. Review and edit before sending.</p></div></div>
    <div className="grid-2">
      <form className="card" onSubmit={generate}><h2><FileSignature size={20} /> Create a tailored draft</h2>
        <div className="form-group mt-3"><label className="form-label">Resume</label><select className="input" required value={form.resume_id} onChange={(e) => setForm({ ...form, resume_id: e.target.value })}><option value="">Choose a resume</option>{resumes.map((r) => <option key={r.id} value={r.id}>{r.filename}</option>)}</select></div>
        <div className="form-row"><div className="form-group"><label className="form-label">Target role</label><input className="input" required value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} placeholder="e.g. Data Analyst" /></div><div className="form-group"><label className="form-label">Company</label><input className="input" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} placeholder="Company name" /></div></div>
        <div className="form-group"><label className="form-label">Job description</label><textarea className="input" required minLength={20} rows={9} value={form.job_description} onChange={(e) => setForm({ ...form, job_description: e.target.value })} placeholder="Paste the role requirements to tailor the letter." /></div>
        <button className="btn btn-primary" disabled={loading || !resumes.length}><Sparkles size={16} /> {loading ? 'Drafting…' : 'Generate cover letter'}</button>
      </form>
      <section className="card"><div className="flex-between"><h2>Preview & edit</h2>{letter && <div className="flex-center gap-2"><button className="btn btn-secondary btn-sm" onClick={copy}><Copy size={14} /> Copy</button><button className="btn btn-secondary btn-sm" onClick={download}><Download size={14} /> Download</button></div>}</div>{letter ? <><p className="text-xs text-muted mt-2">{mode} · editable draft</p><textarea className="input mt-3" aria-label="Cover letter draft" rows={24} value={letter} onChange={(e) => setLetter(e.target.value)} /></> : <div className="empty-state mt-3"><FileSignature size={28} /><p>Your draft will appear here for review.</p></div>}</section>
    </div>
  </div>;
}
