import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  Briefcase,
  Clock,
  Edit3,
  Plus,
  Search,
  Trash2,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import ConfirmDialog from '../components/ConfirmDialog';
import { useToast } from '../context/ToastContext';

const STATUSES = ['Interested', 'Applied', 'Assessment', 'Interview', 'Rejected', 'Offer'];
const STATUS_BADGE = {
  Interested: 'badge-indigo',
  Applied: 'badge-sky',
  Assessment: 'badge-amber',
  Interview: 'badge-indigo',
  Rejected: 'badge-rose',
  Offer: 'badge-emerald',
};

const EMPTY_FORM = {
  company: '',
  job_title: '',
  location: '',
  status: 'Interested',
  application_date: new Date().toISOString().slice(0, 10),
  job_url: '',
  job_description: '',
  notes: '',
};

export default function ApplicationsPage() {
  const toast = useToast();
  const [apps, setApps] = useState([]);
  const [statusCounts, setStatusCounts] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [sortBy, setSortBy] = useState('updated_at');

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  const [historyItem, setHistoryItem] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const qs = new URLSearchParams({
        sort_by: sortBy,
        sort_order: sortBy === 'company' ? 'asc' : 'desc',
        limit: '50',
      });
      if (statusFilter) qs.set('status', statusFilter);
      if (search.trim()) qs.set('search', search.trim());

      const data = await api.get(`/applications?${qs.toString()}`);
      setApps(data.items || []);
      setStatusCounts(data.status_counts || {});
    } catch (err) {
      setError(err.message || 'Unable to load applications.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const t = setTimeout(load, 180);
    return () => clearTimeout(t);
  }, [search, statusFilter, sortBy]);

  const openCreate = () => {
    setEditing(null);
    setForm({ ...EMPTY_FORM, application_date: new Date().toISOString().slice(0, 10) });
    setModalOpen(true);
  };

  const openEdit = (app) => {
    setEditing(app);
    setForm({
      company: app.company || '',
      job_title: app.job_title || '',
      location: app.location || '',
      status: app.status || 'Interested',
      application_date: app.application_date || '',
      job_url: app.job_url || '',
      job_description: app.job_description || '',
      notes: app.notes || '',
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!form.company.trim() || !form.job_title.trim()) {
      toast.error('Company and job title are required.');
      return;
    }
    setSaving(true);
    try {
      if (editing) {
        await api.put(`/applications/${editing.id}`, form);
        toast.success('Application updated.');
      } else {
        await api.post('/applications', form);
        toast.success('Application added.');
      }
      setModalOpen(false);
      load();
    } catch (err) {
      toast.error(err.message || 'Save failed.');
    } finally {
      setSaving(false);
    }
  };

  const handleQuickStatus = async (app, newStatus) => {
    try {
      await api.put(`/applications/${app.id}`, { status: newStatus });
      toast.success(`Moved to ${newStatus}.`);
      load();
    } catch (err) {
      toast.error(err.message || 'Failed to update status.');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.del(`/applications/${deleteTarget.id}`);
      toast.success('Application deleted.');
      setDeleteTarget(null);
      load();
    } catch (err) {
      toast.error(err.message || 'Delete failed.');
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Application Tracker</h1>
          <p className="page-subtitle">Track every saved job, interview stage, note, and status timeline privately.</p>
        </div>
        <button className="btn btn-primary btn-sm" onClick={openCreate}>
          <Plus size={16} /> Add Application
        </button>
      </div>

      {/* Status Filter Pills */}
      <div className="flex flex-wrap gap-2 mb-4">
        <button
          className={`btn btn-sm ${statusFilter === '' ? 'btn-primary' : 'btn-secondary'}`}
          onClick={() => setStatusFilter('')}
        >
          All ({Object.values(statusCounts).reduce((a, b) => a + b, 0)})
        </button>
        {STATUSES.map((st) => (
          <button
            key={st}
            className={`btn btn-sm ${statusFilter === st ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setStatusFilter(statusFilter === st ? '' : st)}
          >
            {st} ({statusCounts[st] || 0})
          </button>
        ))}
      </div>

      {/* Search & Sort Bar */}
      <div className="card mb-4" style={{ padding: 14 }}>
        <div className="flex flex-wrap gap-3" style={{ alignItems: 'center' }}>
          <div style={{ position: 'relative', flex: 1, minWidth: 220 }}>
            <Search size={16} style={{ position: 'absolute', left: 11, top: 11, color: '#94a3b8' }} />
            <input
              className="input"
              style={{ paddingLeft: 34 }}
              placeholder="Search company, role, location, or notes..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="select"
            style={{ width: 'auto', minWidth: 170 }}
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            aria-label="Sort applications"
          >
            <option value="updated_at">Recently updated</option>
            <option value="application_date">Application date</option>
            <option value="match_score">Highest match score</option>
            <option value="company">Company (A–Z)</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="alert alert-danger mb-3">
          <AlertCircle size={17} /> <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="card">Loading applications…</div>
      ) : apps.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon"><Briefcase size={24} /></div>
            <h3>No applications found</h3>
            <p>Add a job manually or click Track from any analyzed job or match result.</p>
            <button className="btn btn-primary" onClick={openCreate}>
              <Plus size={15} /> Add Application
            </button>
          </div>
        </div>
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Company &amp; Role</th>
                  <th>Status</th>
                  <th>Match</th>
                  <th>Date</th>
                  <th>Notes</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {apps.map((app) => (
                  <tr key={app.id}>
                    <td>
                      <strong>{app.job_title}</strong>
                      <div className="text-xs text-muted">
                        {app.company}{app.location ? ` · ${app.location}` : ''}
                      </div>
                    </td>
                    <td>
                      <select
                        className="select"
                        style={{ padding: '5px 9px', fontSize: '0.82rem', width: 'auto' }}
                        value={app.status}
                        onChange={(e) => handleQuickStatus(app, e.target.value)}
                        aria-label={`Status for ${app.job_title}`}
                      >
                        {STATUSES.map((st) => (
                          <option key={st} value={st}>{st}</option>
                        ))}
                      </select>
                    </td>
                    <td>
                      {app.match_score !== null && app.match_score !== undefined ? (
                        <span className="badge badge-indigo">{app.match_score}%</span>
                      ) : (
                        <span className="text-xs text-muted">—</span>
                      )}
                    </td>
                    <td className="text-xs text-muted">{app.application_date || '—'}</td>
                    <td className="text-xs text-muted" style={{ maxWidth: 200, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {app.notes || '—'}
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <div className="flex" style={{ justifyContent: 'flex-end', gap: 5 }}>
                        <button className="btn btn-ghost btn-sm" onClick={() => setHistoryItem(app)} title="Status history">
                          <Clock size={14} />
                        </button>
                        <button className="btn btn-ghost btn-sm" onClick={() => openEdit(app)} title="Edit">
                          <Edit3 size={14} />
                        </button>
                        <button
                          className="btn btn-ghost btn-sm"
                          style={{ color: 'var(--rose-600)' }}
                          onClick={() => setDeleteTarget(app)}
                          title="Delete"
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
        </div>
      )}

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="modal-overlay" role="dialog" aria-modal="true">
          <div className="modal-box" style={{ maxWidth: 560 }}>
            <div className="flex-between mb-3">
              <h3>{editing ? 'Edit Application' : 'Add Application'}</h3>
              <button className="btn btn-ghost btn-sm" onClick={() => setModalOpen(false)}>
                <X size={17} />
              </button>
            </div>
            <form onSubmit={handleSave}>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Company *</label>
                  <input className="input" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} required />
                </div>
                <div className="form-group">
                  <label className="form-label">Job Title *</label>
                  <input className="input" value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} required />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Status</label>
                  <select className="select" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                    {STATUSES.map((st) => <option key={st} value={st}>{st}</option>)}
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Application Date</label>
                  <input type="date" className="input" value={form.application_date} onChange={(e) => setForm({ ...form, application_date: e.target.value })} />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Location</label>
                  <input className="input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
                </div>
                <div className="form-group">
                  <label className="form-label">Job Link (optional)</label>
                  <input className="input" placeholder="https://..." value={form.job_url} onChange={(e) => setForm({ ...form, job_url: e.target.value })} />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Notes</label>
                <textarea className="textarea" style={{ minHeight: 80 }} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? 'Saving…' : 'Save Application'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* History Modal */}
      {historyItem && (
        <div className="modal-overlay" role="dialog" aria-modal="true">
          <div className="modal-box">
            <div className="flex-between mb-3">
              <h3>Status History — {historyItem.job_title}</h3>
              <button className="btn btn-ghost btn-sm" onClick={() => setHistoryItem(null)}>
                <X size={17} />
              </button>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {(historyItem.history || []).map((h, i) => (
                <div key={i} style={{ padding: 10, background: 'var(--bg-page)', borderRadius: 9 }}>
                  <div className="flex-between">
                    <span className={`badge ${STATUS_BADGE[h.status] || 'badge-slate'}`}>{h.status}</span>
                    <span className="text-xs text-muted">{new Date(h.timestamp).toLocaleString()}</span>
                  </div>
                  <p className="text-xs mt-1">{h.note}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Application"
        message={`Delete "${deleteTarget?.job_title}" at ${deleteTarget?.company}?`}
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
