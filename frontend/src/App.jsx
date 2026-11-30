import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { CaseProvider } from './context/CaseContext';
import { AuthGuard } from './components/auth/AuthGuard';
import { AppShell } from './components/layout/AppShell';

import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { DiagnosticStudioPage } from './pages/DiagnosticStudioPage';
import { CasesPage } from './pages/CasesPage';
import { CaseDetailPage } from './pages/CaseDetailPage';
import { AdminPage } from './pages/AdminPage';
import { ProfilePage } from './pages/ProfilePage';
import { NotFoundPage } from './pages/NotFoundPage';

export default function App() {
  return (
    <AuthProvider>
      <CaseProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Auth Route */}
            <Route path="/login" element={<LoginPage />} />

            {/* Protected Clinical App Shell Routes */}
            <Route
              path="/"
              element={
                <AuthGuard>
                  <AppShell />
                </AuthGuard>
              }
            >
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route path="dashboard" element={<DashboardPage />} />
              <Route path="cases" element={<CasesPage />} />
              <Route path="cases/new" element={<DiagnosticStudioPage />} />
              <Route path="cases/:caseId" element={<CaseDetailPage />} />
              <Route path="studio" element={<Navigate to="/cases/new" replace />} />
              <Route path="profile" element={<ProfilePage />} />
              
              {/* ADMIN Protected Route */}
              <Route
                path="admin"
                element={
                  <AuthGuard requiredRole="ADMIN">
                    <AdminPage />
                  </AuthGuard>
                }
              />
              <Route
                path="admin/*"
                element={
                  <AuthGuard requiredRole="ADMIN">
                    <AdminPage />
                  </AuthGuard>
                }
              />
            </Route>

            {/* Catch-all 404 Route */}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </BrowserRouter>
      </CaseProvider>
    </AuthProvider>
  );
}
