import React, { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import AppLayout from './components/AppLayout';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';

import { useAuth } from './context/AuthContext';

const ApplicationsPage = lazy(() => import('./pages/ApplicationsPage'));
const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const ImprovementPage = lazy(() => import('./pages/ImprovementPage'));
const JobAnalyzerPage = lazy(() => import('./pages/JobAnalyzerPage'));
const LandingPage = lazy(() => import('./pages/LandingPage'));
const LoginPage = lazy(() => import('./pages/LoginPage'));
const MatchingPage = lazy(() => import('./pages/MatchingPage'));
const ProfilePage = lazy(() => import('./pages/ProfilePage'));
const RegisterPage = lazy(() => import('./pages/RegisterPage'));
const ResetPasswordPage = lazy(() => import('./pages/ResetPasswordPage'));
const ResumeAnalysisPage = lazy(() => import('./pages/ResumeAnalysisPage'));
const ResumesListPage = lazy(() => import('./pages/ResumesListPage'));
const ResumeUploadPage = lazy(() => import('./pages/ResumeUploadPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));
const SkillGapPage = lazy(() => import('./pages/SkillGapPage'));
const MarketplacePage = lazy(() => import('./pages/MarketplacePage'));
const CoverLetterPage = lazy(() => import('./pages/CoverLetterPage'));
const InterviewPage = lazy(() => import('./pages/InterviewPage'));
const RecruiterPage = lazy(() => import('./pages/RecruiterPage'));
const RecruiterProfilePage = lazy(() => import('./pages/RecruiterProfilePage'));
const CompareJobsPage = lazy(() => import('./pages/CompareJobsPage'));

function ProtectedPage({ children }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

function RolePage({ role, children }) {
  const { user } = useAuth();
  if (user?.role && user.role !== role) {
    return <Navigate to={user.role === 'recruiter' ? '/recruiter' : '/dashboard'} replace />;
  }
  return <ProtectedPage>{children}</ProtectedPage>;
}

function DashboardRoute() {
  const { user } = useAuth();
  return <RolePage role={user?.role === 'recruiter' ? 'recruiter' : 'candidate'}>{user?.role === 'recruiter' ? <RecruiterPage /> : <DashboardPage />}</RolePage>;
}

export function AppRoutes() {
  return (
    <Suspense fallback={<div className="page-content"><div className="card">Loading workspace…</div></div>}>
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />

      <Route path="/dashboard" element={<DashboardRoute />} />
      <Route path="/resumes/upload" element={<RolePage role="candidate"><ResumeUploadPage /></RolePage>} />
      <Route path="/resumes" element={<RolePage role="candidate"><ResumesListPage /></RolePage>} />
      <Route path="/resumes/:id" element={<RolePage role="candidate"><ResumeAnalysisPage /></RolePage>} />
      <Route path="/jobs" element={<RolePage role="candidate"><JobAnalyzerPage /></RolePage>} />
      <Route path="/matching" element={<RolePage role="candidate"><MatchingPage /></RolePage>} />
      <Route path="/compare-jobs" element={<RolePage role="candidate"><CompareJobsPage /></RolePage>} />
      <Route path="/skill-gaps" element={<RolePage role="candidate"><SkillGapPage /></RolePage>} />
      <Route path="/skill-gaps/:analysisId" element={<RolePage role="candidate"><SkillGapPage /></RolePage>} />
      <Route path="/improvement" element={<RolePage role="candidate"><ImprovementPage /></RolePage>} />
      <Route path="/applications" element={<RolePage role="candidate"><ApplicationsPage /></RolePage>} />
      <Route path="/marketplace" element={<RolePage role="candidate"><MarketplacePage /></RolePage>} />
      <Route path="/cover-letter" element={<RolePage role="candidate"><CoverLetterPage /></RolePage>} />
      <Route path="/interview-prep" element={<RolePage role="candidate"><InterviewPage /></RolePage>} />
      <Route path="/recruiter" element={<RolePage role="recruiter"><RecruiterPage /></RolePage>} />
      <Route path="/recruiter/jobs" element={<RolePage role="recruiter"><RecruiterPage /></RolePage>} />
      <Route path="/profile" element={<ProfileRoute />} />
      <Route path="/settings" element={<RolePage role="candidate"><SettingsPage /></RolePage>} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </Suspense>
  );
}

function ProfileRoute() {
  const { user } = useAuth();
  return user?.role === 'recruiter' ? <RolePage role="recruiter"><RecruiterProfilePage /></RolePage> : <RolePage role="candidate"><ProfilePage /></RolePage>;
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
