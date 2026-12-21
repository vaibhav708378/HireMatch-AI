import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { AlertCircle, CheckCircle2, Info, Target, TrendingUp } from 'lucide-react';
import { api } from '../api/client';
import { CardSkeleton } from '../components/Skeletons';

export default function SkillGapPage() {
  const { analysisId } = useParams();
  const navigate = useNavigate();

  const [history, setHistory] = useState([]);
  const [selectedId, setSelectedId] = useState(analysisId || '');
  const [gapData, setGapData] = useState(null);
  const [roadmap, setRoadmap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadHistory() {
      try {
        const res = await api.get('/matching/history?limit=40');
        const items = res.items || [];
        if (!active) return;
        setHistory(items);
        if (!analysisId && items.length > 0) {
          setSelectedId(items[0].id);
        } else if (analysisId) {
          setSelectedId(analysisId);
        } else {
          setLoading(false);
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load match analyses.');
          setLoading(false);
        }
      }
    }
    loadHistory();
    return () => { active = false; };
  }, [analysisId]);

  useEffect(() => {
    if (!selectedId) return;
    let active = true;
    async function loadGap() {
      setLoading(true);
      setError('');
      try {
        const [res, roadmapRes] = await Promise.all([
          api.get(`/skills/gap/${selectedId}`),
          api.get(`/skills/roadmap/${selectedId}`),
        ]);
        if (active) {
          setGapData(res);
          setRoadmap(roadmapRes.roadmap);
        }
      } catch (err) {
        if (active) setError(err.message || 'Failed to load skill gap analysis.');
      } finally {
        if (active) setLoading(false);
      }
    }
    loadGap();
    return () => { active = false; };
  }, [selectedId]);

  const gap = gapData?.gap_analysis;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Skill Gap Analysis</h1>
          <p className="page-subtitle">
            Review matched, missing, and transferable skills along with honest, practical upskilling steps.
          </p>
        </div>

        {history.length > 0 && (
          <select
            className="select"
            style={{ width: 'auto', minWidth: 260 }}
            value={selectedId}
            onChange={(e) => {
              setSelectedId(e.target.value);
              navigate(`/skill-gaps/${e.target.value}`, { replace: true });
            }}
            aria-label="Select analysis"
          >
            {history.map((h) => (
              <option key={h.id} value={h.id}>
                {h.job_title} ({h.overall_match_score}%) — {h.resume_filename}
              </option>
            ))}
          </select>
        )}
      </div>

      {error && (
        <div className="alert alert-danger mb-4">
          <AlertCircle size={17} /> <span>{error}</span>
        </div>
      )}

      {loading ? (
        <CardSkeleton height={300} />
      ) : !gap ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-icon"><Target size={24} /></div>
            <h3>No match analyses yet</h3>
            <p>Run a resume-job match first to generate a detailed skill gap report.</p>
            <Link to="/matching" className="btn btn-primary">Go to Match Results</Link>
          </div>
        </div>
      ) : (
        <>
          <div className="card mb-4">
            <div className="flex-between flex-wrap gap-3">
              <div>
                <h3>{gap.job_title}</h3>
                <p className="text-sm mt-1">{gap.summary}</p>
              </div>
              <span className="badge badge-indigo" style={{ fontSize: '0.9rem', padding: '7px 14px' }}>
                {gap.coverage_percentage}% Direct Coverage
              </span>
            </div>
            <div className="progress-track mt-3">
              <div
                className={`progress-fill ${gap.coverage_percentage >= 75 ? 'emerald' : gap.coverage_percentage >= 45 ? 'amber' : 'rose'}`}
                style={{ width: `${Math.min(100, gap.coverage_percentage)}%` }}
              />
            </div>
          </div>

          <div className="grid-3 mb-4">
            <div className="card">
              <div className="card-header">
                <h3>Matched Skills</h3>
                <span className="badge badge-emerald">{gap.matched_skills?.length || 0}</span>
              </div>
              {gap.matched_skills?.length > 0 ? (
                <div className="chip-list">
                  {gap.matched_skills.map((s) => (
                    <span key={s} className="badge badge-emerald">
                      <CheckCircle2 size={13} /> {s}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted">No exact matches detected.</p>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3>Missing Required Skills</h3>
                <span className="badge badge-rose">{gap.missing_skills?.length || 0}</span>
              </div>
              {gap.missing_skills?.length > 0 ? (
                <div className="chip-list">
                  {gap.missing_skills.map((s) => (
                    <span key={s} className="badge badge-rose">{s}</span>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted">Great! No missing required skills identified.</p>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <h3>Related / Transferable</h3>
                <span className="badge badge-amber">{gap.related_skills?.length || 0}</span>
              </div>
              {gap.related_skills?.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {gap.related_skills.map((rel) => (
                    <div key={rel.missing_skill} style={{ fontSize: '0.84rem', padding: 9, background: 'var(--amber-50)', borderRadius: 9 }}>
                      <strong>{rel.missing_skill}</strong>
                      <div className="text-xs" style={{ color: 'var(--text-secondary)' }}>{rel.note}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted">No transferable skill bridges mapped.</p>
              )}
            </div>
          </div>

          <div className="card mb-4">
            <div className="card-header">
              <h3 className="flex-center"><TrendingUp size={18} color="var(--color-brown)" /> Actionable Upskilling Recommendations</h3>
            </div>
            {gap.recommendations?.length > 0 ? (
              <div className="grid-2" style={{ gap: 16 }}>
                {gap.recommendations.map((rec) => (
                  <div key={rec.skill} style={{ border: '1px solid var(--border-subtle)', borderRadius: 12, padding: 15 }}>
                    <div className="flex-between mb-2">
                      <strong>{rec.skill}</strong>
                      <span className={`badge ${rec.priority === 'High' ? 'badge-rose' : 'badge-amber'}`}>
                        {rec.priority} Priority
                      </span>
                    </div>
                    <div className="text-xs text-muted mb-2">{rec.category}</div>
                    <p className="text-sm mb-2">{rec.reason}</p>
                    <ul style={{ margin: 0, paddingLeft: 17, fontSize: '0.83rem', color: 'var(--text-secondary)' }}>
                      {rec.action_steps.map((step, i) => (
                        <li key={i} style={{ marginBottom: 4 }}>{step}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted">All detected required skills are already present in this resume.</p>
            )}
          </div>

          {roadmap && <section className="card mb-4">
            <div className="card-header"><div><h3>Career Roadmap</h3><p className="text-xs text-muted mt-1">A practical path for {roadmap.job_title}, grounded in this match.</p></div></div>
            <div className="grid-3 mt-3">{roadmap.phases.map((phase) => <article key={phase.number} className="card" style={{ background: 'var(--bg-page)' }}><span className="badge badge-indigo">Phase {phase.number}</span><h3 className="mt-2">{phase.title}</h3><p className="text-sm mt-2">{phase.objective}</p><ul className="text-sm mt-3" style={{ paddingLeft: 18 }}>{phase.activities.map((activity, index) => <li key={index} style={{ marginBottom: 8 }}>{activity}</li>)}</ul></article>)}</div>
            <p className="text-xs text-muted mt-3">{roadmap.notice}</p>
          </section>}

          <div className="alert alert-info text-sm">
            <Info size={16} style={{ flexShrink: 0, marginTop: 2 }} />
            <span>{gap.integrity_note}</span>
          </div>
        </>
      )}
    </div>
  );
}
