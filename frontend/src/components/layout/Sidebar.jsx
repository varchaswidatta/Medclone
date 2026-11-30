import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  Microscope,
  FolderKanban,
  FileText,
  User,
  Shield,
  Layers,
  Sparkles,
} from 'lucide-react';

export function Sidebar() {
  const { role } = useAuth();

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/cases/new', label: 'Diagnostic Studio', icon: Microscope, highlight: true },
    { to: '/cases', label: 'Case Registry', icon: FolderKanban },
    { to: '/profile', label: 'Clinician Profile', icon: User },
  ];

  if (role === 'ADMIN') {
    navItems.push({ to: '/admin', label: 'System Admin', icon: Shield });
  }

  return (
    <aside
      style={{
        width: 'var(--sidebar-width)',
        backgroundColor: 'var(--bg-sidebar)',
        borderRight: '1px solid var(--border-default)',
        display: 'flex',
        flexDirection: 'column',
        flexShrink: 0,
        minHeight: '100vh',
      }}
    >
      {/* Brand Header */}
      <div
        style={{
          height: 'var(--header-height)',
          padding: '0 20px',
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
          borderBottom: '1px solid var(--border-default)',
        }}
      >
        <div
          style={{
            width: '36px',
            height: '36px',
            borderRadius: 'var(--radius-md)',
            background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#ffffff',
            boxShadow: 'var(--shadow-glow-cyan)',
          }}
        >
          <Layers size={20} />
        </div>
        <div>
          <h1 style={{ fontSize: '1.0625rem', fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-display)', letterSpacing: '-0.01em' }}>
            MedViTV2
          </h1>
          <p style={{ fontSize: '0.6875rem', color: 'var(--color-cyan)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Adaptive Routing AI
          </p>
        </div>
      </div>

      {/* Navigation Links */}
      <nav style={{ padding: '20px 12px', flex: 1, display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <div style={{ padding: '0 8px 8px', fontSize: '0.6875rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
          Clinical Workspace
        </div>
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              style={({ isActive }) => ({
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                padding: '10px 14px',
                borderRadius: 'var(--radius-md)',
                fontSize: '0.875rem',
                fontWeight: isActive ? 600 : 500,
                color: isActive ? '#ffffff' : 'var(--text-secondary)',
                backgroundColor: isActive ? 'var(--color-cyan-glow)' : 'transparent',
                border: isActive ? '1px solid rgba(6, 182, 212, 0.4)' : '1px solid transparent',
                textDecoration: 'none',
                transition: 'all 0.15s ease',
              })}
            >
              <Icon size={18} style={{ color: item.highlight ? 'var(--color-cyan)' : 'inherit' }} />
              <span>{item.label}</span>
              {item.highlight && (
                <span
                  style={{
                    marginLeft: 'auto',
                    width: '6px',
                    height: '6px',
                    borderRadius: '50%',
                    backgroundColor: 'var(--color-cyan)',
                    boxShadow: 'var(--shadow-glow-cyan)',
                  }}
                />
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Model Spec Footer Block */}
      <div
        style={{
          padding: '16px',
          margin: '12px',
          backgroundColor: 'var(--bg-card)',
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--border-subtle)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' }}>
          <Sparkles size={14} style={{ color: 'var(--color-cyan)' }} />
          <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-primary)' }}>
            Model D: Local–Global
          </span>
        </div>
        <p style={{ fontSize: '0.6875rem', color: 'var(--text-muted)', lineHeight: 1.4 }}>
          Input-Adaptive Routing with 4-stage DiNA/KAN gating & Quad-CAM explainability.
        </p>
      </div>
    </aside>
  );
}
