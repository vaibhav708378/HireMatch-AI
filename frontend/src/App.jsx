import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import AppLayout from './components/AppLayout';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';

import ApplicationsPage from './pages/ApplicationsPage';
import DashboardPage from './pages/DashboardPage';
import ImprovementPage from './pages/ImprovementPage';
import JobAnalyzerPage from './pages/JobAnalyzerPage';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import MatchingPage from './pages/MatchingPage';
import ProfilePage from './pages/ProfilePage';
import RegisterPage from './pages/RegisterPage';
import ResetPasswordPage from './pages/ResetPasswordPage';
import ResumeAnalysisPage from './pages/ResumeAnalysisPage';
import ResumesListPage from './pages/ResumesListPage';
import ResumeUploadPage from './pages/ResumeUploadPage';
import SettingsPage from './pages/SettingsPage';
import SkillGapPage from './pages/SkillGapPage';
import MarketplacePage from './pages/MarketplacePage';
import CoverLetterPage from './pages/CoverLetterPage';
import InterviewPage from './pages/InterviewPage';
import RecruiterPage from './pages/RecruiterPage';
import RecruiterProfilePage from './pages/RecruiterProfilePage';
import { useAuth } from './context/AuthContext';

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
