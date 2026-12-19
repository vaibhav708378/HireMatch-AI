import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Award,
  Briefcase,
  FileSearch,
  FileText,
  FileUp,
  GitCompare,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import { DashboardSkeleton } from '../components/Skeletons';

const STATUS_COLORS = {
  Interested: '#987654',
  Applied: 'rgba(152,118,84,.8)',
  Assessment: 'rgba(255,255,255,.78)',
  Interview: 'rgba(152,118,84,.55)',
  Rejected: 'rgba(255,255,255,.45)',
  Offer: '#987654',
};

const STATUS_BADGE = {
  Interested: 'badge-indigo',
  Applied: 'badge-sky',
  Assessment: 'badge-amber',
  Interview: 'badge-indigo',
  Rejected: 'badge-rose',
  Offer: 'badge-emerald',
};

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.get('/dashboard/stats');
      setStats(data);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard metrics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return (
      <div>
        <div className="page-header">
          <div>
            <h1>Dashboard</h1>
            <p className="page-subtitle">Loading your workspace analytics…</p>
          </div>
        </div>
        <DashboardSkeleton />
      </div>
    );
  }

  if (error) {
    return (
      <div className="card">
        <div className="alert alert-danger mb-3">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
        <button className="btn btn-primary btn-sm" onClick={load}>
          Retry
        </button>
      </div>
    );
  }

  const totals = stats?.totals || {};
  const statusPieData = (stats?.application_status_distribution || []).filter((d) => d.count > 0);
  const hasAnyData =
    totals.resumes_uploaded > 0 ||
    totals.jobs_analyzed > 0 ||
    totals.analyses_completed > 0 ||
    totals.applications_tracked > 0;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Dashboard</h1>
          <p className="page-subtitle">
            Live summary computed strictly from your MongoDB resumes, analyses, and applications.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/jobs" className="btn btn-secondary btn-sm">
            <FileSearch size={15} /> Analyze Job
          </Link>
          <Link to="/matching" className="btn btn-primary btn-sm">
            <GitCompare size={15} /> New Match Analysis
          </Link>
        </div>
      </div>

      {/* Stat Cards */}
      <div className="grid-stats">
        <div className="stat-card">
          <div>
            <div className="stat-label">Resumes Uploaded</div>
            <div className="stat-value">{totals.resumes_uploaded ?? 0}</div>
            <div className="stat-hint">{totals.unique_skills_detected ?? 0} unique skills detected</div>
          </div>
          <div className="stat-icon indigo"><FileText size={20} /></div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Jobs Analyzed</div>
            <div className="stat-value">{totals.jobs_analyzed ?? 0}</div>
            <div className="stat-hint">{totals.analyses_completed ?? 0} match runs saved</div>
          </div>
          <div className="stat-icon sky"><FileSearch size={20} /></div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Average Match Score</div>
            <div className="stat-value">
              {totals.analyses_completed > 0 ? `${stats.average_match_score}%` : '—'}
            </div>
            <div className="stat-hint">Across completed analyses</div>
          </div>
          <div className="stat-icon emerald"><TrendingUp size={20} /></div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Best Matching Job</div>
            <div className="stat-value" style={{ fontSize: stats?.best_matching_job ? '1.35rem' : '1.7rem' }}>
              {stats?.best_matching_job ? `${stats.best_matching_job.overall_match_score}%` : '—'}
            </div>
            <div className="stat-hint" style={{ maxWidth: 180, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
              {stats?.best_matching_job ? stats.best_matching_job.job_title : 'Run a match to populate'}
            </div>
          </div>
          <div className="stat-icon amber"><Award size={20} /></div>
        </div>
      </div>

      {!hasAnyData && (
        <div className="card mb-4">
          <div className="empty-state">
            <div className="empty-icon"><Sparkles size={24} /></div>
            <h3>Welcome to your HireMatch-AI workspace</h3>
            <p>
              Upload your first PDF, DOCX, or TXT resume, analyze a job description, and run an
              explainable compatibility check to see live charts here.
            </p>
            <div className="flex-center" style={{ justifyContent: 'center', gap: 10 }}>
              <Link to="/resumes/upload" className="btn btn-primary">
                <FileUp size={16} /> Upload Resume
              </Link>
              <Link to="/jobs" className="btn btn-secondary">
                Analyze Job Description
              </Link>
            </div>
          </div>
        </div>
      )}

      {/* Charts Row */}
      <div className="grid-2 mb-4">
        <div className="card">
          <div className="card-header">
            <h3>Match Score Trend</h3>
            <span className="badge badge-slate">Recent {stats?.score_trend?.length || 0}</span>
          </div>
          {stats?.score_trend?.length > 0 ? (
            <div style={{ width: '100%', height: 245 }}>
              <ResponsiveContainer>
                <BarChart data={stats.score_trend} margin={{ top: 8, right: 10, left: -16, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(152,118,84,.22)" />
                  <XAxis dataKey="label" tick={{ fontSize: 11, fill: 'rgba(255,255,255,.55)' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: 'rgba(255,255,255,.55)' }} />
                  <Tooltip />
                  <Bar dataKey="score" name="Overall Score (%)" fill="#987654" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="skill_match" name="Skill Coverage (%)" fill="rgba(255,255,255,.72)" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state" style={{ padding: '44px 16px' }}>
              <p>Complete a resume-job match to visualize scores.</p>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h3>Application Status Distribution</h3>
            <span className="badge badge-slate">{totals.applications_tracked ?? 0} total</span>
          </div>
          {statusPieData.length > 0 ? (
            <div style={{ width: '100%', height: 245, display: 'flex', alignItems: 'center' }}>
              <ResponsiveContainer width="60%" height="100%">
                <PieChart>
                  <Pie
                    data={statusPieData}
                    dataKey="count"
                    nameKey="status"
                    innerRadius={52}
                    outerRadius={84}
                    paddingAngle={3}
                  >
                    {statusPieData.map((entry) => (
                      <Cell key={entry.status} fill={STATUS_COLORS[entry.status] || '#987654'} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
              <div style={{ width: '40%', display: 'flex', flexDirection: 'column', gap: 8 }}>
                {statusPieData.map((entry) => (
                  <div key={entry.status} className="flex-between text-sm">
                    <span className="flex-center">
                      <span
                        style={{
                          width: 10,
                          height: 10,
                          borderRadius: '50%',
                          background: STATUS_COLORS[entry.status] || '#987654',
                          display: 'inline-block',
                        }}
                      />
                      {entry.status}
                    </span>
                    <strong>{entry.count}</strong>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="empty-state" style={{ padding: '44px 16px' }}>
              <p>Track applications to see your pipeline distribution.</p>
              <Link to="/applications" className="btn btn-secondary btn-sm">Open Tracker</Link>
            </div>
          )}
        </div>
      </div>

      {/* Skills & Missing Skills */}
      <div className="grid-2 mb-4">
        <div className="card">
          <div className="card-header">
            <h3>Skills Detected</h3>
            <span className="badge badge-emerald">{stats?.skills_detected?.length || 0} shown</span>
          </div>
          {stats?.skills_detected?.length > 0 ? (
            <div className="chip-list">
              {stats.skills_detected.map((sk) => (
                <span key={sk.name} className="badge badge-indigo">
                  {sk.name} <span style={{ opacity: 0.7 }}>({sk.count})</span>
                </span>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted">No skills extracted yet. Upload a resume to scan.</p>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h3>Top Missing Skills</h3>
            <span className="badge badge-amber">Across matches</span>
          </div>
          {stats?.missing_skills?.length > 0 ? (
            <div className="chip-list">
              {stats.missing_skills.map((ms) => (
                <span key={ms.name} className="badge badge-rose">
                  {ms.name} <span style={{ opacity: 0.75 }}>({ms.count})</span>
                </span>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted">No missing skills recorded yet.</p>
          )}
        </div>
      </div>

      {/* Recent Tables */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3>Recent Analyses</h3>
            <Link to="/matching" className="text-sm flex-center">
              View all <ArrowRight size={14} />
            </Link>
          </div>
          {stats?.recent_analyses?.length > 0 ? (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Role</th>
                    <th>Score</th>
                    <th>Missing</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_analyses.map((a) => (
                    <tr key={a.id}>
                      <td>
                        <Link to={`/skill-gaps/${a.id}`}><strong>{a.job_title}</strong></Link>
                        <div className="text-xs text-muted">{a.company}</div>
                      </td>
                      <td>
                        <span className={`badge ${a.overall_match_score >= 70 ? 'badge-emerald' : a.overall_match_score >= 45 ? 'badge-amber' : 'badge-rose'}`}>
                          {a.overall_match_score}%
                        </span>
                      </td>
                      <td className="text-sm text-muted">
                        {a.missing_skills?.length ? `${a.missing_skills.length} gap(s)` : 'None'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-sm text-muted">No recent match analyses yet.</p>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h3>Recent Applications</h3>
            <Link to="/applications" className="text-sm flex-center">
              Manage <ArrowRight size={14} />
            </Link>
          </div>
          {stats?.recent_applications?.length > 0 ? (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Company / Role</th>
                    <th>Status</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_applications.map((app) => (
                    <tr key={app.id}>
                      <td>
                        <strong>{app.job_title}</strong>
                        <div className="text-xs text-muted">{app.company}</div>
                      </td>
                      <td>
                        <span className={`badge ${STATUS_BADGE[app.status] || 'badge-slate'}`}>
                          {app.status}
                        </span>
                      </td>
                      <td className="text-xs text-muted">{app.application_date}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="flex-center text-sm text-muted" style={{ gap: 8 }}>
              <Briefcase size={16} /> No applications tracked yet.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
