import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  Briefcase,
  CheckCircle2,
  FileSearch,
  GitCompare,
  ShieldCheck,
  Sparkles,
  Target,
  Wand2,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    icon: FileSearch,
    title: 'Multi-Format Resume Parsing',
    text: 'Extract structured contact info, skills, education, projects, internships, and certifications from PDF, DOCX, and TXT resumes.',
  },
  {
    icon: GitCompare,
    title: 'Explainable AI Matching',
    text: 'Combine normalized skill coverage, TF-IDF cosine similarity, semantic ontology alignment, experience, and education with transparent weights.',
  },
  {
    icon: Target,
    title: 'Skill Gap Analysis',
    text: 'Clearly separate matched, missing, and transferable skills with practical learning steps — never encouraging fabricated claims.',
  },
  {
    icon: Wand2,
    title: 'Factual Resume Assistant',
    text: 'Spot weak action verbs, missing sections, clarity issues, and generate role-specific professional summaries strictly from real resume facts.',
  },
  {
    icon: Briefcase,
    title: 'Private Application Tracker',
    text: 'Track saved jobs across Interested, Applied, Assessment, Interview, Rejected, and Offer stages with full status history.',
  },
  {
    icon: ShieldCheck,
    title: 'Privacy & Data Isolation',
    text: 'Bcrypt-hashed passwords, JWT logout revocation, validated file uploads, and strict per-user MongoDB isolation.',
  },
];

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div style={{ minHeight: '100vh', background: '#fff' }}>
      <header className="landing-nav">
        <div className="landing-nav-inner">
          <Link to="/" className="brand-mark" style={{ color: '#0f172a' }}>
            <span className="brand-icon">
              <Sparkles size={18} />
            </span>
            <span>HireMatch-AI</span>
          </Link>

          <div className="flex-center gap-2">
            {isAuthenticated ? (
              <Link to="/dashboard" className="btn btn-primary btn-sm">
                Open Dashboard <ArrowRight size={15} />
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn btn-ghost btn-sm">
                  Sign in
                </Link>
                <Link to="/register" className="btn btn-primary btn-sm">
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <section className="landing-hero">
        <div>
          <span className="badge badge-indigo">
            <Sparkles size={13} /> Explainable NLP &amp; ML Career Platform
          </span>
          <h1 className="hero-title">
            Match your real skills to roles with <span className="hero-gradient">transparent AI</span>
          </h1>
          <p style={{ fontSize: '1.05rem', maxWidth: 560, lineHeight: 1.65 }}>
            Upload your resume, analyze any job description, inspect a transparent 0–100 compatibility
            breakdown, close real skill gaps, and manage applications — all backed by Python, FastAPI,
            spaCy, Scikit-learn, and MongoDB.
          </p>

          <div className="flex flex-wrap gap-3 mt-5">
            <Link to={isAuthenticated ? '/dashboard' : '/register'} className="btn btn-primary btn-lg">
              {isAuthenticated ? 'Go to Dashboard' : 'Create Free Account'} <ArrowRight size={17} />
            </Link>
            <Link to="/login" className="btn btn-secondary btn-lg">
              Sign In
            </Link>
          </div>

          <div className="flex flex-wrap gap-4 mt-5 text-sm text-muted">
            <span className="flex-center"><CheckCircle2 size={15} color="#059669" /> Transparent weights</span>
            <span className="flex-center"><CheckCircle2 size={15} color="#059669" /> PDF / DOCX / TXT</span>
            <span className="flex-center"><CheckCircle2 size={15} color="#059669" /> No fabricated claims</span>
          </div>
        </div>

        <div className="hero-visual-card">
          <div className="flex-between mb-4">
            <span style={{ fontSize: '0.82rem', color: '#94a3b8', fontWeight: 600 }}>
              SAMPLE SCORING FORMULA
            </span>
            <span className="badge" style={{ background: 'rgba(99,102,241,0.2)', color: '#c7d2fe' }}>
              Configurable
            </span>
          </div>

          {[
            { name: 'Technical Skill Alignment', weight: '40%', bar: 82, color: '#6366f1' },
            { name: 'Semantic & TF-IDF Similarity', weight: '30%', bar: 71, color: '#8b5cf6' },
            { name: 'Experience Alignment', weight: '20%', bar: 65, color: '#10b981' },
            { name: 'Education Alignment', weight: '10%', bar: 90, color: '#38bdf8' },
          ].map((row) => (
            <div key={row.name} style={{ marginBottom: 16 }}>
              <div className="flex-between text-sm" style={{ marginBottom: 6 }}>
                <span style={{ color: '#e2e8f0' }}>{row.name}</span>
                <span style={{ color: '#94a3b8', fontFamily: 'var(--font-mono)' }}>{row.weight}</span>
              </div>
              <div style={{ height: 8, background: 'rgba(148,163,184,0.18)', borderRadius: 99 }}>
                <div style={{ height: '100%', width: `${row.bar}%`, background: row.color, borderRadius: 99 }} />
              </div>
            </div>
          ))}

          <div
            style={{
              marginTop: 22,
              padding: '12px 14px',
              background: 'rgba(255,255,255,0.06)',
              borderRadius: 10,
              fontSize: '0.8rem',
              color: '#cbd5e1',
            }}
          >
            <BarChart3 size={14} style={{ display: 'inline', marginRight: 6, verticalAlign: 'middle' }} />
            Scores shown above illustrate the configurable weighting formula. Every real match score in
            your workspace is computed live from your uploaded resume and target job description.
          </div>
        </div>
      </section>

      <section style={{ background: 'var(--bg-page)', padding: '60px 24px', borderTop: '1px solid var(--border-subtle)' }}>
        <div style={{ maxWidth: 1200, margin: '0 auto' }}>
          <div style={{ textAlign: 'center', marginBottom: 38 }}>
            <h2>Built for honest, explainable career insights</h2>
            <p className="mt-2">End-to-end NLP workflows from raw resume file to tracked job applications.</p>
          </div>
          <div className="grid-3">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="card">
                  <div className="stat-icon indigo mb-3">
                    <Icon size={20} />
                  </div>
                  <h3>{f.title}</h3>
                  <p className="mt-2 text-sm">{f.text}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <footer style={{ padding: '26px 24px', borderTop: '1px solid var(--border-subtle)', textAlign: 'center', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
        HireMatch-AI · Decision-support platform built with FastAPI, React, spaCy, Scikit-learn, and MongoDB.
      </footer>
    </div>
  );
}
