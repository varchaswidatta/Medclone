import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { Badge } from '../common/Badge';
import { Button } from '../common/Button';
import { LogOut, User, Activity, ShieldCheck, Cpu } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';

export function Navbar() {
  const { user, role, logout } = useAuth();
  const location = useLocation();

  const getBreadcrumb = () => {
    const path = location.pathname;
    if (path === '/dashboard') return 'Clinical Dashboard';
    if (path.startsWith('/cases/new') || path.startsWith('/studio')) return 'Diagnostic Studio & Ingestion';
    if (path === '/cases') return 'Historical Case Registry';
    if (path.startsWith('/cases/')) return 'Case Inspection';
    if (path === '/profile') return 'Clinician Profile';
    if (path.startsWith('/admin')) return 'System Administration & Audit';
    return 'MedViTV2 Adaptive Studio';
  };

  return (
    <header
      style={{
        height: 'var(--header-height)',
        backgroundColor: 'var(--bg-sidebar)',
        borderBottom: '1px solid var(--border-default)',
        padding: '0 24px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        position: 'sticky',
        top: 0,
        zIndex: 50,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <h2 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Activity size={18} style={{ color: 'var(--color-cyan)' }} />
          <span>{getBreadcrumb()}</span>
        </h2>
        <Badge variant="cyan" icon={Cpu}>
          Flagship Model D (7.17M)
        </Badge>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        {user ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                {user.full_name || user.username}
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                {user.email || user.username}
              </div>
            </div>
            <Badge variant={role === 'ADMIN' ? 'amber' : 'emerald'} icon={ShieldCheck}>
              {role || 'DOCTOR'}
            </Badge>
            <Button variant="ghost" size="sm" icon={LogOut} onClick={logout} aria-label="Sign out">
              Sign Out
            </Button>
          </div>
        ) : (
          <Link to="/login" className="btn btn-primary btn-sm">
            Clinician Login
          </Link>
        )}
      </div>
    </header>
  );
}
