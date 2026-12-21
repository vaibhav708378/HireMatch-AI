import React, { useEffect, useState } from 'react';
import { Building2, Save } from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';

const EMPTY = { company_name: '', company_website: '', industry: '', company_size: '', location: '', bio: '' };
export default function RecruiterProfilePage() {
  const toast = useToast();
  const [form, setForm] = useState(EMPTY);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  useEffect(() => { api.get('/recruiter/profile').then((data) => setForm({ ...EMPTY, ...(data.profile || {}) })).catch((err) => toast.error(err.message || 'Could not load company profile.')).finally(() => setLoading(false)); }, []);
  const save = async (event) => { event.preventDefault(); setSaving(true); try { const data = await api.put('/recruiter/profile', form); setForm({ ...EMPTY, ...(data.profile || {}) }); toast.success('Company profile saved.'); } catch (err) { toast.error(err.message || 'Could not save profile.'); } finally { setSaving(false); } };
  if (loading) return <div className="card">Loading company profile…</div>;
  return <div><div className="page-header"><div><h1>Company Profile</h1><p className="page-subtitle">These details help candidates understand who is hiring.</p></div></div><form className="card" style={{ maxWidth: 850 }} onSubmit={save}><h2><Building2 size={20} /> Organization details</h2><div className="form-row mt-3"><div className="form-group"><label className="form-label">Company name</label><input className="input" minLength={2} value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} /></div><div className="form-group"><label className="form-label">Website</label><input className="input" type="url" placeholder="https://example.com" value={form.company_website} onChange={(e) => setForm({ ...form, company_website: e.target.value })} /></div></div><div className="form-row"><div className="form-group"><label className="form-label">Industry</label><input className="input" value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} /></div><div className="form-group"><label className="form-label">Company size</label><input className="input" placeholder="e.g. 50-200" value={form.company_size} onChange={(e) => setForm({ ...form, company_size: e.target.value })} /></div></div><div className="form-group"><label className="form-label">Location</label><input className="input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></div><div className="form-group"><label className="form-label">About the company</label><textarea className="input" rows={6} maxLength={1500} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} /></div><button className="btn btn-primary" disabled={saving}><Save size={15} /> {saving ? 'Saving…' : 'Save company profile'}</button></form></div>;
}
