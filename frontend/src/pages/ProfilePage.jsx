import React from 'react';
import { useAuth } from '../context/AuthContext';
import { User, ShieldCheck, Mail, Calendar, Key } from 'lucide-react';
import { Badge } from '../components/common/Badge';

export function ProfilePage() {
  const { user } = useAuth();

  if (!user) return null;

  return (
    <div className="page-container" style={{ maxWidth: '800px' }}>
      <div style={{ marginBottom: '24px' }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-display)' }}>
          Clinician Profile & Security
        </h1>
        <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
          Authenticated identity and clinical access privileges
        </p>
      </div>

      <div className="card" style={{ padding: '28px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '20px', marginBottom: '24px', paddingBottom: '20px', borderBottom: '1px solid var(--border-subtle)' }}>
          <div
            style={{
              width: '64px',
              height: '64px',
              borderRadius: '50%',
              backgroundColor: 'rgba(6, 182, 212, 0.15)',
              color: 'var(--color-cyan)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <User size={32} />
          </div>
          <div>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              {user.full_name || user.username}
            </h2>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
              <Badge variant={user.role === 'ADMIN' ? 'amber' : 'emerald'} icon={ShieldCheck}>
                {user.role || 'DOCTOR'}
              </Badge>
              <span style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
                License: {user.license_number || 'MD-RESEARCH-2026'}
              </span>
            </div>
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div style={{ backgroundColor: 'var(--bg-surface)', padding: '16px', borderRadius: 'var(--radius-md)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-muted)', fontSize: '0.75rem', marginBottom: '4px' }}>
              <Mail size={14} />
              <span>Registered Email</span>
            </div>
            <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
              {user.email || `${user.username}@hospital.org`}
            </div>
          </div>

          <div style={{ backgroundColor: 'var(--bg-surface)', padding: '16px', borderRadius: 'var(--radius-md)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-muted)', fontSize: '0.75rem', marginBottom: '4px' }}>
              <Key size={14} />
              <span>Account UUID</span>
            </div>
            <div className="telemetry-num" style={{ fontSize: '0.8125rem', color: 'var(--color-cyan)', wordBreak: 'break-all' }}>
              {user.id || 'usr-default'}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
