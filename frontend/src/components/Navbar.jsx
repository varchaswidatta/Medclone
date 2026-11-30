import React from 'react';
import { Activity, ShieldCheck, Cpu, FileText, BarChart3, Database, UserCheck } from 'lucide-react';

export default function Navbar({
  species,
  setSpecies,
  onOpenBenchmarks,
  onOpenReport,
  onOpenHistory,
  hasResults
}) {
  return (
    <header style={{
      position: 'sticky',
      top: 0,
      zIndex: 50,
      background: 'rgba(7, 10, 19, 0.85)',
      backdropFilter: 'blur(20px)',
      borderBottom: '1px solid var(--border-subtle)',
      padding: '0.85rem 2rem'
    }}>
      <div style={{
        maxWidth: '1440px',
        margin: '0 auto',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        {/* Brand */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
          <div style={{
            width: '38px',
            height: '38px',
            borderRadius: '10px',
            background: 'linear-gradient(135deg, #06b6d4 0%, #6366f1 100%)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 0 15px rgba(6, 182, 212, 0.4)'
          }}>
            <Activity size={22} color="#070a13" strokeWidth={2.5} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <h1 style={{ fontSize: '1.15rem', fontWeight: 800, letterSpacing: '-0.02em' }}>
                MedViT<span style={{ color: 'var(--cyan-primary)' }}>V2</span>
              </h1>
              <span className="badge badge-cyan" style={{ fontSize: '0.65rem' }}>ENTERPRISE CLINICAL PLATFORM</span>
            </div>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Input-Adaptive Vision Transformer &bull; Doctor-in-the-Loop Signoff
            </p>
          </div>
        </div>

        {/* Center: Species Domain Switcher */}
        <div style={{
          display: 'flex',
          background: 'rgba(15, 23, 42, 0.9)',
          padding: '0.25rem',
          borderRadius: 'var(--radius-full)',
          border: '1px solid var(--border-subtle)'
        }}>
          <button
            onClick={() => setSpecies('human')}
            className={`btn btn-sm ${species === 'human' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ borderRadius: 'var(--radius-full)' }}
          >
            Human Medicine
          </button>
          <button
            onClick={() => setSpecies('veterinary')}
            className={`btn btn-sm ${species === 'veterinary' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ borderRadius: 'var(--radius-full)' }}
          >
            Veterinary Mode
          </button>
        </div>

        {/* Right Navigation & Actions */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <button
            onClick={onOpenHistory}
            className="btn btn-secondary btn-sm"
          >
            <Database size={15} />
            Case Database
          </button>

          <button
            onClick={onOpenBenchmarks}
            className="btn btn-secondary btn-sm"
          >
            <BarChart3 size={15} />
            Benchmarks
          </button>

          {hasResults && (
            <button
              onClick={onOpenReport}
              className="btn btn-primary btn-sm"
            >
              <FileText size={15} />
              Clinical PDF
            </button>
          )}

          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.4rem',
            padding: '0.35rem 0.75rem',
            background: 'rgba(16, 185, 129, 0.08)',
            border: '1px solid rgba(16, 185, 129, 0.25)',
            borderRadius: 'var(--radius-full)',
            fontSize: '0.75rem',
            color: 'var(--emerald-primary)'
          }}>
            <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: 'var(--emerald-primary)', boxShadow: '0 0 8px var(--emerald-primary)' }}></span>
            PostgreSQL Active
          </div>
        </div>
      </div>
    </header>
  );
}
