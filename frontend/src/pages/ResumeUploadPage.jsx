import React, { useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, CheckCircle2, FileText, FileUp, Sparkles } from 'lucide-react';
import { api } from '../api/client';
import { useToast } from '../context/ToastContext';

const ALLOWED_EXTS = ['.pdf', '.docx', '.txt'];
const MAX_MB = 5;

export default function ResumeUploadPage() {
  const inputRef = useRef(null);
  const navigate = useNavigate();
  const toast = useToast();

  const [dragging, setDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [error, setError] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadedResume, setUploadedResume] = useState(null);

  const validateAndSelect = (file) => {
    setError('');
    setUploadedResume(null);
    if (!file) return;

    const ext = file.name.slice(file.name.lastIndexOf('.')).toLowerCase();
    if (!ALLOWED_EXTS.includes(ext)) {
      setError('Unsupported format. Please select a PDF, DOCX, or TXT resume.');
      setSelectedFile(null);
      return;
    }
    if (file.size === 0) {
      setError('The selected file appears to be empty.');
      setSelectedFile(null);
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`File size exceeds ${MAX_MB} MB limit.`);
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer?.files?.[0];
    validateAndSelect(file);
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setError('Please choose a resume file first.');
      return;
    }
    setUploading(true);
    setError('');
    try {
      const form = new FormData();
      form.append('file', selectedFile);
      const res = await api.upload('/resumes/upload', form);
      setUploadedResume(res.resume);
      toast.success('Resume uploaded and parsed successfully!');
    } catch (err) {
      setError(err.message || 'Resume upload failed. Please try a different file.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Upload Resume</h1>
          <p className="page-subtitle">
            Supported formats: PDF, DOCX, and TXT (up to {MAX_MB} MB). Scanned image-only PDFs cannot be parsed without OCR.
          </p>
        </div>
        <Link to="/resumes" className="btn btn-secondary btn-sm">
          View My Resumes
        </Link>
      </div>

      <div className="grid-2">
        <div className="card">
          <div
            className={`dropzone ${dragging ? 'dragging' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => inputRef.current?.click()}
            role="button"
            tabIndex={0}
            aria-label="Upload resume dropzone"
            onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') inputRef.current?.click(); }}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.docx,.txt"
              style={{ display: 'none' }}
              onChange={(e) => validateAndSelect(e.target.files?.[0])}
            />
            <div className="empty-icon">
              <FileUp size={24} />
            </div>
            <h3>Drag &amp; drop your resume here</h3>
            <p className="text-sm mt-2">or click to browse from your computer (.pdf, .docx, .txt)</p>
            {selectedFile && (
              <div className="badge badge-indigo mt-3" style={{ padding: '6px 12px', fontSize: '0.84rem' }}>
                <FileText size={14} /> {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
              </div>
            )}
          </div>

          {error && (
            <div className="alert alert-danger mt-3" role="alert">
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{error}</span>
            </div>
          )}

          <div className="flex-between mt-4">
            <span className="text-xs text-muted">Files are stored securely per user account.</span>
            <button
              className="btn btn-primary"
              onClick={handleUpload}
              disabled={!selectedFile || uploading}
            >
              {uploading ? 'Extracting & Analyzing…' : 'Upload & Parse Resume'}
            </button>
          </div>
        </div>

        <div className="card">
          <h3>What HireMatch-AI Extracts</h3>
          <p className="text-sm mt-2 mb-3">
            Missing or unclear fields are honestly reported as <strong>Not detected</strong> — never fabricated.
          </p>
          <div className="grid-2" style={{ gap: 10 }}>
            {[
              '1. Full name',
              '2. Email address',
              '3. Phone number',
              '4. Technical skills',
              '5. Programming languages',
              '6. Frameworks & libraries',
              '7. Databases',
              '8. Education',
              '9. Work experience',
              '10. Internships',
              '11. Projects',
              '12. Certifications',
            ].map((item) => (
              <div key={item} className="flex-center text-sm" style={{ color: 'var(--text-secondary)' }}>
                <CheckCircle2 size={15} color="var(--color-brown-hover)" />
                {item}
              </div>
            ))}
          </div>

          <div className="alert alert-info mt-4">
            <Sparkles size={16} style={{ flexShrink: 0, marginTop: 2 }} />
            <span>
              Mentioning a skill in a resume does not verify proficiency. Review extracted results before running match scores.
            </span>
          </div>
        </div>
      </div>

      {uploadedResume && (
        <div className="card mt-4">
          <div className="card-header">
            <div>
              <h3>Parsed Preview: {uploadedResume.filename}</h3>
              <p className="text-xs text-muted mt-1">
                {uploadedResume.word_count} words extracted · {uploadedResume.technical_skills?.length || 0} skills detected
              </p>
            </div>
            <div className="flex gap-2">
              <button
                className="btn btn-primary btn-sm"
                onClick={() => navigate(`/resumes/${uploadedResume.id}`)}
              >
                Open Full Analysis
              </button>
              <Link to="/matching" className="btn btn-secondary btn-sm">
                Match Against a Job
              </Link>
            </div>
          </div>

          {uploadedResume.extraction_warnings?.length > 0 && (
            <div className="alert alert-warning mb-3">
              <AlertCircle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>{uploadedResume.extraction_warnings.join(' ')}</div>
            </div>
          )}

          <div className="form-row mb-3">
            <div>
              <div className="text-xs text-muted">Full Name</div>
              <strong>{uploadedResume.full_name || 'Not detected'}</strong>
            </div>
            <div>
              <div className="text-xs text-muted">Email</div>
              <strong>{uploadedResume.primary_email || 'Not detected'}</strong>
            </div>
          </div>

          <div className="mb-3">
            <div className="text-xs text-muted mb-2">Detected Technical Skills</div>
            {uploadedResume.technical_skills?.length > 0 ? (
              <div className="chip-list">
                {uploadedResume.technical_skills.map((s) => (
                  <span key={s} className="badge badge-indigo">{s}</span>
                ))}
              </div>
            ) : (
              <span className="text-sm text-muted">Not detected</span>
            )}
          </div>

          <div>
            <div className="text-xs text-muted mb-2">Extracted Text Preview</div>
            <div className="preview-box">{uploadedResume.resume_text}</div>
          </div>
        </div>
      )}
    </div>
  );
}
