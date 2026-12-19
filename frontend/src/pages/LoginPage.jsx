import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AlertCircle, CheckCircle2, Lock, Mail, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function LoginPage() {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from?.pathname || '/dashboard';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [forgotMode, setForgotMode] = useState(false);
  const [resetMsg, setResetMsg] = useState(null);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    if (!email.trim() || !password) {
      setError('Please enter both your email address and password.');
      return;
    }
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      toast.success('Welcome back to HireMatch-AI.');
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.message || 'Invalid email or password.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleForgot = async (e) => {
    e.preventDefault();
    setError('');
    setResetMsg(null);
    if (!email.trim()) {
      setError('Please enter your account email address.');
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.post('/auth/forgot-password', { email: email.trim() });
      setResetMsg(res);
    } catch (err) {
      setError(err.message || 'Unable to process password reset request.');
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
            Analyze. Match. Grow.
          </h1>
          <p style={{ color: '#cbd5e1', marginTop: 14, maxWidth: 420 }}>
            Sign in to access your uploaded resumes, explainable match reports, skill gap roadmaps,
            and private job application tracker.
          </p>
        </div>
        <p style={{ color: '#94a3b8', fontSize: '0.82rem' }}>
          Secured with bcrypt password hashing, JWT authentication, and per-user MongoDB isolation.
        </p>
      </div>

      <div className="auth-main">
        <div className="auth-card">
          <div className="mb-4">
            <h2>{forgotMode ? 'Reset password' : 'Welcome back'}</h2>
            <p className="text-sm mt-2">
              {forgotMode
                ? 'Enter your email address to check reset link availability.'
                : 'Sign in to continue to your HireMatch-AI workspace.'}
            </p>
          </div>

          {error && (
            <div className="alert alert-danger mb-3" role="alert">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{error}</span>
            </div>
          )}

          {resetMsg && (
            <div className={`alert ${resetMsg.sent ? 'alert-success' : 'alert-warning'} mb-3`}>
              <CheckCircle2 size={17} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{resetMsg.message}</span>
            </div>
          )}

          {!forgotMode ? (
            <form onSubmit={handleLogin} noValidate>
              <div className="form-group">
                <label htmlFor="login-email" className="form-label">Email address</label>
                <div style={{ position: 'relative' }}>
                  <Mail size={16} style={{ position: 'absolute', left: 11, top: 12, color: '#94a3b8' }} />
                  <input
                    id="login-email"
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
                <div className="flex-between">
                  <label htmlFor="login-password" className="form-label">Password</label>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    style={{ padding: 0, color: 'var(--brand-600)', fontWeight: 500 }}
                    onClick={() => { setForgotMode(true); setError(''); setResetMsg(null); }}
                  >
                    Forgot password?
                  </button>
                </div>
                <div style={{ position: 'relative' }}>
                  <Lock size={16} style={{ position: 'absolute', left: 11, top: 12, color: '#94a3b8' }} />
                  <input
                    id="login-password"
                    type="password"
                    className="input"
                    style={{ paddingLeft: 36 }}
                    placeholder="Enter your password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    autoComplete="current-password"
                    required
                  />
                </div>
              </div>

              <button type="submit" className="btn btn-primary btn-block mt-3" disabled={submitting}>
                {submitting ? 'Signing in…' : 'Sign in'}
              </button>
            </form>
          ) : (
            <form onSubmit={handleForgot} noValidate>
              <div className="form-group">
                <label htmlFor="forgot-email" className="form-label">Account email</label>
                <input
                  id="forgot-email"
                  type="email"
                  className="input"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
              <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
                {submitting ? 'Checking…' : 'Send reset link'}
              </button>
              <button
                type="button"
                className="btn btn-ghost btn-block mt-2"
                onClick={() => { setForgotMode(false); setError(''); setResetMsg(null); }}
              >
                Back to sign in
              </button>
            </form>
          )}

          <p className="text-sm mt-4" style={{ textAlign: 'center' }}>
            New to HireMatch-AI? <Link to="/register"><strong>Create an account</strong></Link>
          </p>
        </div>
      </div>
    </div>
  );
}
