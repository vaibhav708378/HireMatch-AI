import React, { useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import { api } from '../api/client';
import { CardSkeleton } from '../components/Skeletons';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function ProfilePage() {
  const { refreshUser } = useAuth();
  const toast = useToast();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    headline: '',
    location: '',
    phone: '',
    target_role: '',
    linkedin_url: '',
    github_url: '',
    bio: '',
  });

  useEffect(() => {
    async function load() {
      try {
        const data = await api.get('/profile');
        const p = data.profile || {};
        setForm({
          full_name: p.full_name || '',
          email: p.email || '',
          headline: p.headline || '',
          location: p.location || '',
          phone: p.phone || '',
          target_role: p.target_role || '',
          linkedin_url: p.linkedin_url || '',
          github_url: p.github_url || '',
          bio: p.bio || '',
        });
      } catch (err) {
        toast.error(err.message || 'Unable to load profile.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put('/profile', {
        full_name: form.full_name,
        headline: form.headline,
        location: form.location,
        phone: form.phone,
        target_role: form.target_role,
        linkedin_url: form.linkedin_url,
        github_url: form.github_url,
        bio: form.bio,
      });
      await refreshUser();
      toast.success('Profile updated.');
    } catch (err) {
      toast.error(err.message || 'Failed to save profile.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <CardSkeleton height={300} />;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>User Profile</h1>
          <p className="page-subtitle">Manage your personal details and career preferences.</p>
        </div>
      </div>

      <div className="card" style={{ maxWidth: 780 }}>
        <form onSubmit={handleSubmit}>
          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="form-label">Email Address</label>
              <input className="input" value={form.email} disabled style={{ background: '#f1f5f9' }} />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Headline</label>
              <input className="input" placeholder="e.g. CS Student & Aspiring ML Engineer" value={form.headline} onChange={(e) => setForm({ ...form, headline: e.target.value })} />
            </div>
            <div className="form-group">
              <label className="form-label">Target Role</label>
              <input className="input" placeholder="e.g. Python Developer" value={form.target_role} onChange={(e) => setForm({ ...form, target_role: e.target.value })} />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Location</label>
              <input className="input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
            </div>
            <div className="form-group">
              <label className="form-label">Phone</label>
              <input className="input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label className="form-label">LinkedIn URL</label>
              <input className="input" placeholder="https://linkedin.com/in/..." value={form.linkedin_url} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} />
            </div>
            <div className="form-group">
              <label className="form-label">GitHub URL</label>
              <input className="input" placeholder="https://github.com/..." value={form.github_url} onChange={(e) => setForm({ ...form, github_url: e.target.value })} />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Short Bio</label>
            <textarea className="textarea" style={{ minHeight: 100 }} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
          </div>

          <button type="submit" className="btn btn-primary" disabled={saving}>
            <Save size={16} /> {saving ? 'Saving…' : 'Save Profile'}
          </button>
        </form>
      </div>
    </div>
  );
}
