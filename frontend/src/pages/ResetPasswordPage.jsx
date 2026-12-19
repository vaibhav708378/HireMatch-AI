import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { AlertCircle, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const token = params.get('token') || '';
  const toast = useToast();
  const navigate = useNavigate();

  const [newPassword, setNewPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!token) {
      setError('Missing reset token.');
      return;
    }
    if (newPassword.length < 8 || !/[A-Za-z]/.test(newPassword) || !/\d/.test(newPassword)) {
      setError('Password must be at least 8 characters with letters and numbers.');
      return;
    }
    if (newPassword !== confirm) {
      setError('Passwords do not match.');
      return;
    }
    setBusy(true);
    try {
      await api.post('/auth/reset-password', { token, new_password: newPassword });
      toast.success('Password updated! Please sign in.');
      navigate('/login');
    } catch (err) {
      setError(err.message || 'Unable to reset password.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-main" style={{ minHeight: '100vh' }}>
      <div className="auth-card">
        <Link to="/" className="brand-mark mb-4" style={{ color: '#0f172a' }}>
          <span className="brand-icon"><Sparkles size={18} /></span>
          <span>HireMatch-AI</span>
        </Link>
        <h2>Set a new password</h2>
        <p className="text-sm mt-2 mb-4">Choose a strong password for your account.</p>

        {error && (
          <div className="alert alert-danger mb-3" role="alert">
            <AlertCircle size={17} /> <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="reset-pw">New password</label>
            <input
              id="reset-pw"
              type="password"
              className="input"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="reset-confirm">Confirm new password</label>
            <input
              id="reset-confirm"
              type="password"
              className="input"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              required
            />
          </div>
          <button type="submit" className="btn btn-primary btn-block" disabled={busy}>
            {busy ? 'Updating…' : 'Reset password'}
          </button>
        </form>
      </div>
    </div>
  );
}
