import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, Eye, FileText, FileUp, Trash2 } from 'lucide-react';
import { api } from '../api/client';
import ConfirmDialog from '../components/ConfirmDialog';
import { CardSkeleton } from '../components/Skeletons';
import { useToast } from '../context/ToastContext';

export default function ResumesListPage() {
  const toast = useToast();
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.get('/resumes?limit=50');
      setResumes(data.items || []);
    } catch (err) {
      setError(err.message || 'Unable to load resumes.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.del(`/resumes/${deleteTarget.id}`);
      toast.success('Resume deleted securely.');
      setResumes((prev) => prev.filter((r) => r.id !== deleteTarget.id));
      setDeleteTarget(null);
    } catch (err) {
      toast.error(err.message || 'Failed to delete resume.');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>My Resumes</h1>
          <p className="page-subtitle">Manage, inspect, replace, or delete your uploaded resumes.</p>
        </div>
        <Link to="/resumes/upload" className="btn btn-primary btn-sm">
          <FileUp size={15} /> Upload Resume
        </Link>
      </div>

      {error && (
        <div className="alert alert-danger mb-3">
          <AlertCircle size={17} /> <span>{error}</span>
        </div>
      )}

      {loading ? (
        <CardSkeleton height={220} />
      ) : resumes.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon"><FileText size={24} /></div>
            <h3>No resumes uploaded yet</h3>
            <p>Upload a PDF, DOCX, or TXT resume to extract skills and match against job descriptions.</p>
            <Link to="/resumes/upload" className="btn btn-primary">
              <FileUp size={15} /> Upload Resume
            </Link>
          </div>
        </div>
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>File / Candidate</th>
                  <th>Skills</th>
                  <th>Words</th>
                  <th>Uploaded</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {resumes.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <Link to={`/resumes/${r.id}`}><strong>{r.filename}</strong></Link>
                      <div className="text-xs text-muted">
                        {r.full_name || 'Name not detected'} · {r.primary_email || 'Email not detected'}
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-indigo">
                        {r.technical_skills?.length || r.skills?.length || 0} skills
                      </span>
                    </td>
                    <td className="text-sm text-muted">{r.word_count || 0}</td>
                    <td className="text-xs text-muted">
                      {r.created_at ? new Date(r.created_at).toLocaleDateString() : '—'}
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <div className="flex" style={{ justifyContent: 'flex-end', gap: 6 }}>
                        <Link to={`/resumes/${r.id}`} className="btn btn-secondary btn-sm">
                          <Eye size={14} /> Analysis
                        </Link>
                        <button
                          className="btn btn-ghost btn-sm"
                          style={{ color: 'var(--rose-600)' }}
                          onClick={() => setDeleteTarget(r)}
                          aria-label={`Delete ${r.filename}`}
                        >
                          <Trash2 size={15} />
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

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Resume"
        message={`Permanently delete "${deleteTarget?.filename}" and remove the stored file from disk?`}
        confirmLabel="Delete"
        busy={deleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
