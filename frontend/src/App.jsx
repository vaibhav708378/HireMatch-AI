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

function ProtectedPage({ children }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />

      <Route path="/dashboard" element={<ProtectedPage><DashboardPage /></ProtectedPage>} />
      <Route path="/resumes/upload" element={<ProtectedPage><ResumeUploadPage /></ProtectedPage>} />
      <Route path="/resumes" element={<ProtectedPage><ResumesListPage /></ProtectedPage>} />
      <Route path="/resumes/:id" element={<ProtectedPage><ResumeAnalysisPage /></ProtectedPage>} />
      <Route path="/jobs" element={<ProtectedPage><JobAnalyzerPage /></ProtectedPage>} />
      <Route path="/matching" element={<ProtectedPage><MatchingPage /></ProtectedPage>} />
      <Route path="/skill-gaps" element={<ProtectedPage><SkillGapPage /></ProtectedPage>} />
      <Route path="/skill-gaps/:analysisId" element={<ProtectedPage><SkillGapPage /></ProtectedPage>} />
      <Route path="/improvement" element={<ProtectedPage><ImprovementPage /></ProtectedPage>} />
      <Route path="/applications" element={<ProtectedPage><ApplicationsPage /></ProtectedPage>} />
      <Route path="/profile" element={<ProtectedPage><ProfilePage /></ProtectedPage>} />
      <Route path="/settings" element={<ProtectedPage><SettingsPage /></ProtectedPage>} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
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
