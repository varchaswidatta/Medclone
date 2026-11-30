import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { ShieldAlert } from 'lucide-react';

export function AuthGuard({ children, requiredRole = null }) {
  const { user, loading, isAuthenticated } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <LoadingSpinner message="Verifying clinician credentials..." size="lg" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (requiredRole && user?.role !== requiredRole) {
    return (
      <div className="page-container" style={{ paddingTop: '60px' }}>
        <div className="card text-center" style={{ maxWidth: '560px', margin: '0 auto', textAlign: 'center', padding: '48px 24px' }}>
          <div
            style={{
              width: '56px',
              height: '56px',
              borderRadius: '50%',
              backgroundColor: 'rgba(244, 63, 94, 0.1)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 auto 16px',
              color: '#f43f5e',
            }}
          >
            <ShieldAlert size={32} />
          </div>
          <h3 style={{ fontSize: '1.25rem', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
            403 — Unauthorized Access
          </h3>
          <p style={{ fontSize: '0.875rem', color: '#94a3b8', marginBottom: '24px', lineHeight: 1.5 }}>
            Your account role (<strong style={{ color: '#06b6d4' }}>{user?.role}</strong>) does not have administrative privileges to view this section.
          </p>
          <a href="/dashboard" className="btn btn-secondary" style={{ display: 'inline-block' }}>
            Return to Clinical Dashboard
          </a>
        </div>
      </div>
    );
  }

  return children;
}
