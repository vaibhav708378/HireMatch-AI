import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, Lock, Mail, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import BrandLogo from '../components/BrandLogo';

export default function RegisterPage() {
  const { register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [role, setRole] = useState('candidate');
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
      await register(fullName.trim(), email.trim(), password, role);
      toast.success('Account created! Welcome to HireMatch-AI.');
      navigate(role === 'recruiter' ? '/recruiter' : '/dashboard', { replace: true });
    } catch (err) {
      setError(err.message || 'Unable to create account.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-aside">
        <BrandLogo />
        <div>
          <h1 style={{ color: '#fff', fontSize: '2.1rem', lineHeight: 1.2 }}>
            Build an honest edge in your job search
          </h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: 14, maxWidth: 420 }}>
            Every resume, analysis, and application stays strictly private to your account.
          </p>
        </div>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>
          Zero hardcoded scores · Transparent NLP pipelines
        </p>
      </div>

      <div className="auth-main">
        <div className="auth-card">
          <BrandLogo className="auth-card-brand" />
          <div className="mb-4">
            <h2>Create your account</h2>
            <p className="text-sm mt-2">Choose the workspace that fits your work.</p>
          </div>

          {error && (
            <div className="alert alert-danger mb-3" role="alert">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            <fieldset className="form-group" style={{ border: 0, padding: 0, marginLeft: 0, marginRight: 0 }}>
              <legend className="form-label">I am joining as</legend>
              <div className="role-choice-grid">
                <label className={`role-choice ${role === 'candidate' ? 'selected' : ''}`}>
                  <input type="radio" name="account-role" value="candidate" checked={role === 'candidate'} onChange={() => setRole('candidate')} />
                  <span><strong>Candidate</strong><small>Find jobs and improve your applications</small></span>
                </label>
                <label className={`role-choice ${role === 'recruiter' ? 'selected' : ''}`}>
                  <input type="radio" name="account-role" value="recruiter" checked={role === 'recruiter'} onChange={() => setRole('recruiter')} />
                  <span><strong>Recruiter</strong><small>Post openings and review applicants</small></span>
                </label>
              </div>
            </fieldset>
            <div className="form-group">
              <label htmlFor="reg-name" className="form-label">Full name</label>
              <div style={{ position: 'relative' }}>
                <User size={16} style={{ position: 'absolute', left: 11, top: 12, color: 'var(--text-muted)' }} />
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
                <Mail size={16} style={{ position: 'absolute', left: 11, top: 12, color: 'var(--text-muted)' }} />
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
                <Lock size={16} style={{ position: 'absolute', left: 11, top: 12, color: 'var(--text-muted)' }} />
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
                <Lock size={16} style={{ position: 'absolute', left: 11, top: 12, color: 'var(--text-muted)' }} />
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
