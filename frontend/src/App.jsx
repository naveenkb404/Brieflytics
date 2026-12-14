import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { BriefProvider } from './context/BriefContext';
import { ToastProvider } from './context/ToastContext';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute } from './components/auth/ProtectedRoute';
import { PublicLayout } from './components/layout/PublicLayout';
import { AppLayout } from './components/layout/AppLayout';
import { LandingPage } from './pages/LandingPage';
import { AboutPage } from './pages/AboutPage';
import { SignInPage } from './pages/SignInPage';
import { WorkspacePage } from './pages/WorkspacePage';
import { AnalysisPage } from './pages/AnalysisPage';
import { ProjectBriefPage } from './pages/ProjectBriefPage';
import { ClientQuestionsPage } from './pages/ClientQuestionsPage';
import { AlignmentPortalPage } from './pages/AlignmentPortalPage';
import { ScopeIntelligencePage } from './pages/ScopeIntelligencePage';
import { ScopeChangesPage } from './pages/ScopeChangesPage';
import { SowGeneratorPage } from './pages/SowGeneratorPage';
import { SavedBriefsPage } from './pages/SavedBriefsPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { ProfileSettingsPage } from './pages/ProfileSettingsPage';
import { PublicClarificationPage } from './pages/PublicClarificationPage';

export function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BriefProvider>
            <BrowserRouter>
              <Routes>
                {/* Public Routes */}
                <Route element={<PublicLayout />}>
                  <Route path="/" element={<LandingPage />} />
                  <Route path="/about" element={<AboutPage />} />
                  <Route path="/signin" element={<SignInPage />} />
                </Route>

                {/* Public Standalone Client Clarification Form (No Auth Required) */}
                <Route path="/clarify/:token" element={<PublicClarificationPage />} />

                {/* Protected Workspace, Core Output & Advanced Routes */}
                <Route
                  element={
                    <ProtectedRoute>
                      <AppLayout />
                    </ProtectedRoute>
                  }
                >
                  <Route path="/workspace" element={<WorkspacePage />} />
                  <Route path="/analysis" element={<AnalysisPage />} />
                  <Route path="/brief" element={<ProjectBriefPage />} />
                  <Route path="/questions" element={<ClientQuestionsPage />} />
                  <Route path="/alignment" element={<AlignmentPortalPage />} />
                  <Route path="/scope-intelligence" element={<ScopeIntelligencePage />} />
                  <Route path="/scope-changes" element={<ScopeChangesPage />} />
                  <Route path="/sow" element={<SowGeneratorPage />} />
                  <Route path="/workspace/briefs" element={<SavedBriefsPage />} />
                  <Route path="/workspace/analytics" element={<AnalyticsPage />} />
                  <Route path="/workspace/settings" element={<ProfileSettingsPage />} />
                </Route>

                {/* Fallback */}
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </BrowserRouter>
          </BriefProvider>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}

export default App;
