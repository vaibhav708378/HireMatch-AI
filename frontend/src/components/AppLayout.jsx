import React, { useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Briefcase,
  ChevronDown,
  FileSearch,
  FileText,
  FileUp,
  GitCompare,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  Target,
  User,
  Wand2,
  X,
  Globe2,
  FileSignature,
  MessageCircle,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import BrandLogo from './BrandLogo';

const CANDIDATE_NAV_GROUPS = [
  {
    label: 'Workspace',
    items: [
      { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
      { to: '/resumes/upload', label: 'Upload Resume', icon: FileUp },
      { to: '/resumes', label: 'My Resumes', icon: FileText },
      { to: '/jobs', label: 'Job Analyzer', icon: FileSearch },
      { to: '/marketplace', label: 'Job Marketplace', icon: Globe2 },
    ],
  },
  {
    label: 'AI Analysis',
    items: [
      { to: '/matching', label: 'Match Results', icon: GitCompare },
      { to: '/compare-jobs', label: 'Compare Jobs', icon: GitCompare },
      { to: '/skill-gaps', label: 'Skill Gap Analysis', icon: Target },
      { to: '/improvement', label: 'Resume Improvement', icon: Wand2 },
      { to: '/cover-letter', label: 'Cover Letter', icon: FileSignature },
      { to: '/interview-prep', label: 'Interview Prep', icon: MessageCircle },
    ],
  },
  {
    label: 'Career',
    items: [
      { to: '/applications', label: 'Applications', icon: Briefcase },
      { to: '/profile', label: 'Profile', icon: User },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

const RECRUITER_NAV_GROUPS = [
  { label: 'Recruiting', items: [
    { to: '/recruiter', label: 'Recruiter Dashboard', icon: LayoutDashboard },
    { to: '/recruiter/jobs', label: 'Jobs & Candidates', icon: Users },
    { to: '/profile', label: 'Company Profile', icon: User },
  ] },
];

export default function AppLayout({ children }) {
  const { user, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  const initials = (user?.full_name || user?.email || 'U')
    .split(/\s+/)
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const handleLogout = async () => {
    setMenuOpen(false);
    await logout();
    toast.info('Signed out safely.');
    navigate('/login');
  };

  return (
    <div className="app-shell">
      <div
        className={`sidebar-backdrop ${sidebarOpen ? 'open' : ''}`}
        onClick={() => setSidebarOpen(false)}
      />

      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`} aria-label="Main navigation">
        <div className="sidebar-brand">
          <BrandLogo to="/dashboard" className="brand-mark" />
          <button
            className="mobile-menu-btn"
            style={{ color: 'var(--text-secondary)', borderColor: 'var(--border-strong)' }}
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav">
          {(user?.role === 'recruiter' ? RECRUITER_NAV_GROUPS : CANDIDATE_NAV_GROUPS).map((group) => (
            <div key={group.label}>
              <div className="nav-section-label">{group.label}</div>
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === '/resumes' || item.to === '/dashboard' || item.to === '/recruiter'}
                    className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                    onClick={() => setSidebarOpen(false)}
                  >
                    <Icon size={17} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button className="nav-link" style={{ width: '100%', background: 'transparent', border: 'none', cursor: 'pointer' }} onClick={handleLogout}>
            <LogOut size={17} />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={19} />
            </button>
          <span className="text-sm text-muted" style={{ fontWeight: 500 }}>
              {user?.role === 'recruiter' ? 'Recruiting workspace · Explainable candidate review' : 'Explainable AI Resume Screening & Job Matching'}
            </span>
          </div>

          <div className="topbar-right">
            {user?.role !== 'recruiter' && <Link to="/resumes/upload" className="btn btn-primary btn-sm"><FileUp size={15} />Upload Resume</Link>}

            <div className="dropdown">
              <button
                className="avatar-btn"
                onClick={() => setMenuOpen((prev) => !prev)}
                aria-expanded={menuOpen}
                aria-haspopup="menu"
              >
                <span className="avatar-circle">{initials}</span>
                <span style={{ maxWidth: 130, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {user?.full_name || 'Account'}
                </span>
                <ChevronDown size={15} />
              </button>

              {menuOpen && (
                <>
                  <div
                    style={{ position: 'fixed', inset: 0, zIndex: 45 }}
                    onClick={() => setMenuOpen(false)}
                  />
                  <div className="dropdown-menu" role="menu">
                    <div className="dropdown-header">
                      <strong>{user?.full_name}</strong>
                      <span>{user?.email}</span>
                    </div>
                    <Link to="/profile" className="dropdown-item" onClick={() => setMenuOpen(false)}>
                      <User size={15} /> Profile
                    </Link>
                    <Link to="/settings" className="dropdown-item" onClick={() => setMenuOpen(false)}>
                      <Settings size={15} /> Scoring Settings
                    </Link>
                    <button className="dropdown-item danger" onClick={handleLogout}>
                      <LogOut size={15} /> Sign out
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </header>

        <main className="page-content" key={location.pathname}>{children}</main>
        <footer className="app-footer">
          <BrandLogo to="/dashboard" className="app-footer-brand" />
          <span>© {new Date().getFullYear()} HireMatch AI</span>
        </footer>
      </div>
    </div>
  );
}
