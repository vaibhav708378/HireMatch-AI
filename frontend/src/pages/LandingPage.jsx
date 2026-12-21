import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BriefcaseBusiness,
  ChevronRight,
  FileSearch,
  Github,
  Menu,
  ScanSearch,
  Target,
  UploadCloud,
  WandSparkles,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import BrandLogo from '../components/BrandLogo';

const FEATURES = [
  { icon: ScanSearch, title: 'AI Resume Analysis', text: 'Extract structured experience, education, skills, projects, and certifications from your resume.' },
  { icon: Target, title: 'Smart Job Matching', text: 'Compare resumes with roles using explainable skill, semantic, experience, and education signals.' },
  { icon: FileSearch, title: 'Skill Gap Detection', text: 'Identify matched, missing, and transferable skills without encouraging fabricated claims.' },
  { icon: UploadCloud, title: 'Resume Parsing', text: 'Parse PDF, DOCX, and TXT resumes into a usable, structured career profile.' },
  { icon: WandSparkles, title: 'Career Recommendations', text: 'Receive practical improvement and learning guidance grounded in resume evidence.' },
];

const STEPS = [
  { icon: UploadCloud, title: 'Upload Your Resume', text: 'Add a PDF, DOCX, or TXT resume securely.' },
  { icon: ScanSearch, title: 'AI Analyzes Your Skills', text: 'HireMatch extracts and evaluates career evidence.' },
  { icon: BriefcaseBusiness, title: 'Discover Matching Jobs', text: 'Explore roles through transparent match signals.' },
  { icon: WandSparkles, title: 'Improve Your Opportunities', text: 'Close real skill gaps and strengthen applications.' },
];

function Counter({ value, suffix = '' }) {
  const [count, setCount] = useState(0);
  const ref = useRef(null);

  useEffect(() => {
    const node = ref.current;
    if (typeof IntersectionObserver === 'undefined') {
      setCount(value);
      return undefined;
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      const duration = 900;
      const started = performance.now();
      const tick = (now) => {
        const progress = Math.min((now - started) / duration, 1);
        setCount(Math.round(value * (1 - Math.pow(1 - progress, 3))));
        if (progress < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
      observer.disconnect();
    }, { threshold: 0.35 });
    if (node) observer.observe(node);
    return () => observer.disconnect();
  }, [value]);

  return <strong ref={ref}>{count}{suffix}</strong>;
}

export default function LandingPage() {
  const { isAuthenticated } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    if (typeof IntersectionObserver === 'undefined') {
      document.querySelectorAll('.reveal').forEach((node) => node.classList.add('is-visible'));
      return undefined;
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) entry.target.classList.add('is-visible');
      });
    }, { threshold: 0.14 });
    document.querySelectorAll('.reveal').forEach((node) => observer.observe(node));
    return () => observer.disconnect();
  }, []);

  const startHref = isAuthenticated ? '/dashboard' : '/register';

  return (
    <div className="landing-page">
      <header className="landing-nav">
        <div className="landing-nav-inner">
          <BrandLogo className="landing-brand" />
          <nav className={`landing-links ${menuOpen ? 'open' : ''}`} aria-label="Primary navigation">
            <a href="#home" onClick={() => setMenuOpen(false)}>Home</a>
            <a href="#features" onClick={() => setMenuOpen(false)}>Features</a>
            <a href="#how-it-works" onClick={() => setMenuOpen(false)}>How It Works</a>
            <a href="#about" onClick={() => setMenuOpen(false)}>About</a>
            <div className="landing-mobile-actions">
              {isAuthenticated ? (
                <Link to="/dashboard" className="landing-btn landing-btn-primary" onClick={() => setMenuOpen(false)}>Dashboard <ArrowRight size={16} /></Link>
              ) : (
                <>
                  <Link to="/login" className="landing-btn landing-btn-ghost" onClick={() => setMenuOpen(false)}>Login</Link>
                  <Link to="/register" className="landing-btn landing-btn-primary" onClick={() => setMenuOpen(false)}>Get Started</Link>
                </>
              )}
            </div>
          </nav>
          <div className="landing-actions">
            {isAuthenticated ? (
              <Link to="/dashboard" className="landing-btn landing-btn-primary">Dashboard <ArrowRight size={16} /></Link>
            ) : (
              <>
                <Link to="/login" className="landing-btn landing-btn-ghost">Login</Link>
                <Link to="/register" className="landing-btn landing-btn-primary">Get Started</Link>
              </>
            )}
          </div>
          <button className="landing-menu" onClick={() => setMenuOpen((open) => !open)} aria-label="Toggle navigation">
            {menuOpen ? <X /> : <Menu />}
          </button>
        </div>
      </header>

      <main>
        <section className="landing-hero" id="home">
          <div className="hero-glow" />
          <div className="hero-copy reveal">
            <img className="landing-hero-logo" src="/hirematch-ai-logo.png" alt="HireMatch AI" />
            <div className="hero-eyebrow"><span /> AI-powered career intelligence</div>
            <h1>Find Your Perfect <em>Career Match.</em></h1>
            <p>HireMatch AI turns resume evidence into clear job matches, actionable skill insights, and a more focused career journey.</p>
            <div className="hero-ctas">
              <Link to={startHref} className="landing-btn landing-btn-primary landing-btn-lg">Get Started <ArrowRight size={18} /></Link>
              <a href="#features" className="landing-btn landing-btn-secondary landing-btn-lg">Explore Features</a>
            </div>
            <div className="hero-proof">
              <span><b>3</b> resume formats</span>
              <span><b>Explainable</b> matching</span>
            </div>
          </div>

          <div className="hero-product reveal">
            <div className="product-orbit orbit-one" />
            <div className="product-orbit orbit-two" />
            <div className="match-panel">
              <div className="match-panel-head">
                <div>
                  <small>Compatibility analysis</small>
                  <strong>Senior Product Engineer</strong>
                </div>
                <span>Live</span>
              </div>
              <div className="match-score">
                <div className="score-ring"><strong>86</strong><span>% match</span></div>
                <div className="match-signals">
                  <div><span>Technical skills</span><b>Strong</b></div>
                  <div><span>Experience</span><b>Aligned</b></div>
                  <div><span>Skill gaps</span><b>3 identified</b></div>
                </div>
              </div>
              <div className="signal-bars">
                <div><i style={{ '--bar': '92%' }} /></div>
                <div><i style={{ '--bar': '78%' }} /></div>
                <div><i style={{ '--bar': '64%' }} /></div>
              </div>
            </div>
          </div>
        </section>

        <section className="landing-section" id="features">
          <div className="section-heading reveal">
            <span>Platform capabilities</span>
            <h2>Clarity for every career decision.</h2>
            <p>Purpose-built tools that turn complex career data into useful, transparent insight.</p>
          </div>
          <div className="feature-grid">
            {FEATURES.map(({ icon: Icon, title, text }, index) => (
              <article className="feature-card reveal" style={{ '--delay': `${index * 70}ms` }} key={title}>
                <div className="feature-icon"><Icon size={22} /></div>
                <h3>{title}</h3>
                <p>{text}</p>
                <ChevronRight className="feature-arrow" size={18} />
              </article>
            ))}
          </div>
        </section>

        <section className="landing-section how-section" id="how-it-works">
          <div className="section-heading reveal">
            <span>How it works</span>
            <h2>From resume to opportunity.</h2>
          </div>
          <div className="steps-grid">
            {STEPS.map(({ icon: Icon, title, text }, index) => (
              <article className="step-card reveal" style={{ '--delay': `${index * 80}ms` }} key={title}>
                <div className="step-number">0{index + 1}</div>
                <div className="feature-icon"><Icon size={21} /></div>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="stats-section reveal" aria-label="Project statistics">
          <div><Counter value={3} /><span>Supported resume formats</span></div>
          <div><Counter value={6} /><span>Core AI workflow areas</span></div>
          <div><Counter value={100} suffix="/100" /><span>Explainable match scale</span></div>
        </section>

        <section className="cta-section reveal" id="about">
          <div>
            <span>Ready to find your direction?</span>
            <h2>Put your experience in context.</h2>
            <p>Explore transparent career intelligence built around the facts in your resume.</p>
          </div>
          <Link to={startHref} className="landing-btn landing-btn-primary landing-btn-lg">Try HireMatch AI <ArrowRight size={18} /></Link>
        </section>
      </main>

      <footer className="landing-footer">
        <div className="footer-brand">
          <BrandLogo className="landing-footer-brand" />
          <p>Explainable AI resume screening and job matching.</p>
        </div>
        <div className="footer-links">
          <a href="#features">Features</a>
          <a href="#how-it-works">How It Works</a>
          <a href="#about">About</a>
          <a href="https://github.com/vaibhav708378/HireMatch-AI" target="_blank" rel="noreferrer"><Github size={16} /> GitHub</a>
        </div>
        <small>© {new Date().getFullYear()} HireMatch AI. All rights reserved.</small>
      </footer>
    </div>
  );
}
