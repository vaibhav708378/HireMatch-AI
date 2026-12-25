import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '../App';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';

function renderAt(route = '/') {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

describe('HireMatch-AI Frontend', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('renders the landing page with primary CTAs', async () => {
    renderAt('/');
    expect(await screen.findByRole('heading', { name: /find your perfect career match/i })).toBeInTheDocument();
    expect((await screen.findAllByRole('link', { name: /get started/i })).length).toBeGreaterThanOrEqual(1);
    expect((await screen.findAllByRole('link', { name: /login/i })).length).toBeGreaterThanOrEqual(1);
  });

  it('redirects unauthenticated users from /dashboard to /login', async () => {
    renderAt('/dashboard');
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /welcome back/i })).toBeInTheDocument();
    });
  });

  it('validates login form and handles invalid login error', async () => {
    const user = userEvent.setup();
    renderAt('/login');

    await user.click(screen.getByRole('button', { name: /^sign in$/i }));
    expect(await screen.findByText(/enter both your email address and password/i)).toBeInTheDocument();

    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: false,
      status: 401,
      headers: { get: () => 'application/json' },
      json: async () => ({ detail: 'Invalid email or password.' }),
    });

    await user.type(screen.getByLabelText(/email address/i), 'bad@example.com');
    await user.type(screen.getByLabelText(/password/i), 'wrongpass1');
    await user.click(screen.getByRole('button', { name: /^sign in$/i }));

    expect(await screen.findByText(/invalid email or password/i)).toBeInTheDocument();
  });

  it('validates registration password strength and mismatch', async () => {
    const user = userEvent.setup();
    renderAt('/register');

    await user.type(await screen.findByLabelText(/full name/i), 'Test User');
    await user.type(await screen.findByLabelText(/email address/i), 'test@example.com');
    await user.type(await screen.findByLabelText(/^password$/i), 'short');
    await user.type(await screen.findByLabelText(/confirm password/i), 'short');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(await screen.findByText(/at least 8 characters/i)).toBeInTheDocument();
  });

  it('registers a recruiter account and opens the recruiter workspace', async () => {
    const user = userEvent.setup();
    global.fetch = vi.fn(async (url, options = {}) => {
      const path = String(url);
      const data = path.includes('/auth/register')
        ? { access_token: 'recruiter-token', user: { id: 'r1', full_name: 'Riya Recruiter', email: 'riya@example.com', role: 'recruiter' } }
        : path.includes('/recruiter/dashboard')
          ? { totals: { jobs: 0, published_jobs: 0, applications: 0, status_counts: {} }, recent_jobs: [] }
          : path.includes('/recruiter/profile')
            ? { profile: { company_name: '' } }
            : { items: [] };
      return { ok: true, status: path.includes('/auth/register') ? 201 : 200, headers: { get: () => 'application/json' }, json: async () => data };
    });
    renderAt('/register');
    await user.type(await screen.findByLabelText(/full name/i), 'Riya Recruiter');
    await user.type(await screen.findByLabelText(/email address/i), 'riya@example.com');
    await user.click(screen.getByRole('radio', { name: /recruiter/i }));
    await user.type(await screen.findByLabelText(/^password$/i), 'Recruiter123');
    await user.type(await screen.findByLabelText(/confirm password/i), 'Recruiter123');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(await screen.findByRole('heading', { name: /recruiter workspace/i })).toBeInTheDocument();
    const registrationCall = global.fetch.mock.calls.find(([url]) => String(url).includes('/auth/register'));
    expect(JSON.parse(registrationCall[1].body).role).toBe('recruiter');
  });

  it('renders dashboard with live database stats when authenticated', async () => {
    localStorage.setItem('hirematch_access_token', 'fake-jwt-token');
    localStorage.setItem(
      'hirematch_user',
      JSON.stringify({ id: 'u1', full_name: 'Vaibhav Patil', email: 'v@example.com' })
    );

    global.fetch = vi.fn((url) => {
      if (String(url).includes('/auth/me')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: { get: () => 'application/json' },
          json: async () => ({ user: { id: 'u1', full_name: 'Vaibhav Patil', email: 'v@example.com' } }),
        });
      }
      if (String(url).includes('/dashboard/stats')) {
        return Promise.resolve({
          ok: true,
          status: 200,
          headers: { get: () => 'application/json' },
          json: async () => ({
            totals: {
              resumes_uploaded: 2,
              jobs_analyzed: 3,
              analyses_completed: 2,
              applications_tracked: 1,
              unique_skills_detected: 9,
            },
            average_match_score: 74.5,
            best_matching_job: { job_title: 'Python AI Engineer', overall_match_score: 82.1 },
            skills_detected: [{ name: 'Python', count: 2 }],
            missing_skills: [{ name: 'Docker', count: 1 }],
            application_status_distribution: [{ status: 'Applied', count: 1 }],
            score_trend: [{ label: 'Python AI', score: 82.1, skill_match: 80 }],
            recent_analyses: [],
            recent_applications: [],
          }),
        });
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        headers: { get: () => 'application/json' },
        json: async () => ({}),
      });
    });

    renderAt('/dashboard');

    // The authenticated route and dashboard are lazy loaded; allow both imports
    // and their mocked API request to resolve before asserting dashboard data.
    expect(await screen.findByText('74.5%', {}, { timeout: 5000 })).toBeInTheDocument();
    expect(screen.getByText('Python AI Engineer')).toBeInTheDocument();
    expect(screen.getByText(/Docker/)).toBeInTheDocument();
  });

  it('rejects unsupported resume file format on upload page', async () => {
    const user = userEvent.setup({ applyAccept: false });
    localStorage.setItem('hirematch_access_token', 'fake-jwt-token');
    localStorage.setItem(
      'hirematch_user',
      JSON.stringify({ id: 'u1', full_name: 'Vaibhav', email: 'v@example.com' })
    );
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: { get: () => 'application/json' },
      json: async () => ({ user: { id: 'u1', full_name: 'Vaibhav', email: 'v@example.com' } }),
    });

    const { container } = renderAt('/resumes/upload');
    await screen.findByRole('heading', { name: /upload resume/i });

    const input = container.querySelector('input[type="file"]');
    const badFile = new File(['MZ'], 'script.exe', { type: 'application/octet-stream' });
    await user.upload(input, badFile);

    expect(await screen.findByText(/unsupported format/i)).toBeInTheDocument();
  });
});
