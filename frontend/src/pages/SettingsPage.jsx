import React, { useEffect, useState } from 'react';
import { CheckCircle2, Save, Sliders, XCircle } from 'lucide-react';
import { api } from '../api/client';
import { CardSkeleton } from '../components/Skeletons';
import { useToast } from '../context/ToastContext';

export default function SettingsPage() {
  const toast = useToast();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [weights, setWeights] = useState({ skills: 40, semantic: 30, experience: 20, education: 10 });
  const [capabilities, setCapabilities] = useState({});
  const [prefs, setPrefs] = useState({ email_notifications: false, compact_tables: false });

  useEffect(() => {
    async function load() {
      try {
        const data = await api.get('/profile');
        if (data.profile?.scoring_weights) setWeights(data.profile.scoring_weights);
        setPrefs({
          email_notifications: Boolean(data.profile?.email_notifications),
          compact_tables: Boolean(data.profile?.compact_tables),
        });
        setCapabilities(data.server_capabilities || {});
      } catch (err) {
        toast.error(err.message || 'Failed to load settings.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    const total = Object.values(weights).reduce((a, b) => a + Number(b), 0);
    if (total <= 0) {
      toast.error('At least one weight must be greater than 0.');
      return;
    }
    setSaving(true);
    try {
      const res = await api.put('/profile', {
        scoring_weights: weights,
        email_notifications: prefs.email_notifications,
        compact_tables: prefs.compact_tables,
      });
      if (res.profile?.scoring_weights) setWeights(res.profile.scoring_weights);
      toast.success('Settings saved and weights normalized to 100%.');
    } catch (err) {
      toast.error(err.message || 'Unable to save settings.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <CardSkeleton height={280} />;

  const sum = Object.values(weights).reduce((a, b) => a + Number(b), 0);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Settings</h1>
          <p className="page-subtitle">Configure default matching weights and inspect connected backend AI/email services.</p>
        </div>
      </div>

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <div className="card">
          <div className="card-header">
            <h3 className="flex-center"><Sliders size={18} color="var(--color-brown)" /> Default Match Weights</h3>
            <span className="badge badge-slate">Sum: {Math.round(sum)}%</span>
          </div>
          <p className="text-sm mb-4">
            Weights are automatically normalized to 100% when saved and used as the default for new analyses.
          </p>

          <form onSubmit={handleSave}>
            {[
              { key: 'skills', label: 'Technical Skill Alignment' },
              { key: 'semantic', label: 'Semantic & TF-IDF Similarity' },
              { key: 'experience', label: 'Relevant Experience' },
              { key: 'education', label: 'Education Alignment' },
            ].map((item) => (
              <div key={item.key} className="form-group">
                <div className="flex-between">
                  <label className="form-label">{item.label}</label>
                  <span className="mono text-sm">{weights[item.key]}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={weights[item.key]}
                  onChange={(e) => setWeights({ ...weights, [item.key]: Number(e.target.value) })}
                />
              </div>
            ))}

            <button
              type="button"
              className="btn btn-secondary btn-sm mb-4"
              onClick={() => setWeights({ skills: 40, semantic: 30, experience: 20, education: 10 })}
            >
              Reset to 40 / 30 / 20 / 10
            </button>

            <div className="form-group">
              <label className="flex-center text-sm" style={{ cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={prefs.compact_tables}
                  onChange={(e) => setPrefs({ ...prefs, compact_tables: e.target.checked })}
                />
                Prefer compact table density
              </label>
            </div>

            <button type="submit" className="btn btn-primary" disabled={saving}>
              <Save size={15} /> {saving ? 'Saving…' : 'Save Settings'}
            </button>
          </form>
        </div>

        <div className="card">
          <h3 className="mb-3">Server Capabilities</h3>
          <p className="text-sm mb-3">
            Honest status of optional integrations configured via backend <code>.env</code>.
          </p>

          {[
            {
              label: 'External LLM Summary API',
              ok: capabilities.llm_configured,
              desc: capabilities.llm_configured
                ? `Configured (${capabilities.llm_provider})`
                : 'Not configured — using factual offline NLP template engine.',
            },
            {
              label: 'Sentence Transformers Embeddings',
              ok: capabilities.sentence_transformers_enabled,
              desc: capabilities.sentence_transformers_status === 'ready'
                ? 'Loaded and ready for dense cosine similarity.'
                : capabilities.sentence_transformers_status === 'configured_not_loaded'
                  ? 'Configured and installed; model loads lazily on the first match.'
                  : capabilities.sentence_transformers_status === 'model_load_failed'
                    ? 'Model loading failed; matches use the local TF-IDF and skill-ontology fallback.'
                    : capabilities.sentence_transformers_status === 'dependency_missing'
                      ? 'Configured, but the sentence-transformers package is missing; matches use the local fallback.'
                      : 'Disabled; matches use the local TF-IDF and skill-ontology engine.',
            },
            {
              label: 'spaCy Resume Entities',
              ok: capabilities.spacy_status === 'ready',
              desc: capabilities.spacy_status === 'ready'
                ? 'English NLP pipeline is loaded for supplemental person, organization, date, and location extraction.'
                : `Optional parser unavailable (${capabilities.spacy_status || 'unknown'}); rule-based extraction remains active.`,
            },
            {
              label: 'Cross-Encoder Candidate Reranking',
              ok: capabilities.cross_encoder_status === 'ready',
              desc: capabilities.cross_encoder_status === 'ready'
                ? 'Reranks up to 20 shortlisted recruiter candidates; the relevance index is not a hiring probability.'
                : `Optional and ${capabilities.cross_encoder_status || 'not configured'}; existing explainable ranking remains active.`,
            },
            {
              label: 'Scanned Resume OCR',
              ok: capabilities.ocr_status === 'ready',
              desc: capabilities.ocr_status === 'ready'
                ? 'PaddleOCR is ready and runs only when normal PDF extraction returns no text.'
                : `Optional and ${capabilities.ocr_status || 'not configured'}; text-based PDF extraction remains active.`,
            },
            {
              label: 'Validated Learning-to-Rank',
              ok: capabilities.lightgbm_ranker_status === 'ready',
              desc: capabilities.lightgbm_ranker_status === 'ready'
                ? 'Validated LightGBM model is loaded. Scores are cohort-relative and require human review.'
                : `Optional and ${capabilities.lightgbm_ranker_status || 'not configured'}; explainable ranking remains active.`,
            },
            {
              label: 'SMTP Forgot-Password Email',
              ok: capabilities.email_reset_configured,
              desc: capabilities.email_reset_configured
                ? 'Configured for password reset links.'
                : 'Not configured — set SMTP_HOST and SMTP_FROM_EMAIL in .env.',
            },
          ].map((cap) => (
            <div key={cap.label} style={{ padding: 12, border: '1px solid var(--border-subtle)', borderRadius: 10, marginBottom: 10 }}>
              <div className="flex-between mb-1">
                <strong className="text-sm">{cap.label}</strong>
                {cap.ok ? (
                  <span className="badge badge-emerald"><CheckCircle2 size={13} /> Active</span>
                ) : (
                  <span className="badge badge-slate"><XCircle size={13} /> Optional / Off</span>
                )}
              </div>
              <p className="text-xs text-muted">{cap.desc}</p>
            </div>
          ))}

          <p className="text-xs text-muted mt-3">
            Maximum resume upload size: <strong>{capabilities.max_upload_size_mb || 5} MB</strong>
          </p>
        </div>
      </div>
    </div>
  );
}
