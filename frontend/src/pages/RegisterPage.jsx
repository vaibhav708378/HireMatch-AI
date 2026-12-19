import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, Lock, Mail, Sparkles, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function RegisterPage() {
  const { register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (fullName.trim().length < 2) {
      setError('Full name must be at least 2 characters.');
      return;
    }
    if (!email.includes('@')) {
      setError('Please enter a valid email address.');
      return;
    }
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError('Password must be at least 8 characters and include both letters and numbers.');
      return;
    }
    if (password !== confirm) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    try {
      await register(fullName.trim(), email.trim(), password);
      toast.success('Account created! Welcome to HireMatch-AI.');
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(err.message || 'Unable to create account.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-aside">
        <Link to="/" className="brand-mark">
          <span className="brand-icon"><Sparkles size={18} /></span>
          <span>HireMatch-AI</span>
        </Link>
        <div>
          <h1 style={{ color: '#fff', fontSize: '2.1rem', lineHeight: 1.2 }}>
            Build an honest edge in your job search
          </h1>
          <p style={{ color: '#cbd5e1', marginTop: 14, maxWidth: 420 }}>
            Every resume, analysis, and application stays strictly private to your account.
          </p>
        </div>
        <p style={{ color: '#94a3b8', fontSize: '0.82rem' }}>
          Zero hardcoded scores · Transparent NLP pipelines
        </p>
      </div>

      <div className="auth-main">
        <div className="auth-card">
          <div className="mb-4">
            <h2>Create your account</h2>
            <p className="text-sm mt-2">Start screening resumes and matching jobs in minutes.</p>
          </div>

          {error && (
            <div className="alert alert-danger mb-3" role="alert">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            <div className="form-group">
              <label htmlFor="reg-name" className="form-label">Full name</label>
              <div style={{ position: 'relative' }}>
                <User size={16} style={{ position: 'absolute', left: 11, top: 12, color: '#94a3b8' }} />
                <input
                  id="reg-name"
                  type="text"
                  className="input"
                  style={{ paddingLeft: 36 }}
                  placeholder="Your full name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="reg-email" className="form-label">Email address</label>
              <div style={{ position: 'relative' }}>
                <Mail size={16} style={{ position: 'absolute', left: 11, top: 12, color: '#94a3b8' }} />
                <input
                  id="reg-email"
                  type="email"
                  className="input"
                  style={{ paddingLeft: 36 }}
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  autoComplete="email"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="reg-password" className="form-label">Password</label>
              <div style={{ position: 'relative' }}>
                <Lock size={16} style={{ position: 'absolute', left: 11, top: 12, color: '#94a3b8' }} />
                <input
                  id="reg-password"
                  type="password"
                  className="input"
                  style={{ paddingLeft: 36 }}
                  placeholder="Min 8 chars with letters & numbers"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="new-password"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="reg-confirm" className="form-label">Confirm password</label>
              <div style={{ position: 'relative' }}>
                <Lock size={16} style={{ position: 'absolute', left: 11, top: 12, color: '#94a3b8' }} />
                <input
                  id="reg-confirm"
                  type="password"
                  className="input"
                  style={{ paddingLeft: 36 }}
                  placeholder="Re-enter your password"
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                  autoComplete="new-password"
                  required
                />
              </div>
            </div>

            <button type="submit" className="btn btn-primary btn-block mt-3" disabled={submitting}>
              {submitting ? 'Creating account…' : 'Create account'}
            </button>
          </form>

          <p className="text-sm mt-4" style={{ textAlign: 'center' }}>
            Already have an account? <Link to="/login"><strong>Sign in</strong></Link>
          </p>
        </div>
      </div>
    </div>
  );
}
