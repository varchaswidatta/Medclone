import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { caseService } from '../services/caseService';
import { CaseTable } from '../components/cases/CaseTable';
import { Button } from '../components/common/Button';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorAlert } from '../components/common/ErrorAlert';
import { FolderKanban, Plus, Filter, Search, RefreshCw } from 'lucide-react';

export function CasesPage() {
  const [cases, setCases] = useState([]);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchCases = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await caseService.listCases({
        status: statusFilter || undefined,
        limit: 50,
      });
      setCases(resp.items || []);
      setTotal(resp.total || 0);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    fetchCases();
  }, [fetchCases]);

  const filteredCases = cases.filter((c) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      c.patient_synthetic_id.toLowerCase().includes(q) ||
      c.id.toLowerCase().includes(q) ||
      (c.modality && c.modality.toLowerCase().includes(q))
    );
  });

  return (
    <div className="page-container">
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-display)' }}>
            Clinical Case Study Registry
          </h1>
          <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
            Searchable audit registry of de-identified imaging cases and triage findings
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <Button variant="secondary" icon={RefreshCw} onClick={fetchCases} loading={loading}>
            Refresh
          </Button>
          <Link to="/cases/new" className="btn btn-primary">
            <Plus size={16} />
            <span>New Analysis</span>
          </Link>
        </div>
      </div>

      {error && <ErrorAlert error={error} onRetry={fetchCases} />}

      {/* Filter & Search Controls */}
      <div className="card" style={{ marginBottom: '20px', padding: '16px 20px' }}>
        <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', alignItems: 'center' }}>
          {/* Search Input */}
          <div style={{ flex: 1, minWidth: '240px', position: 'relative' }}>
            <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            <input
              type="text"
              className="input-field"
              style={{ paddingLeft: '36px' }}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by Patient ID, Case UUID, or Modality..."
            />
          </div>

          {/* Status Dropdown */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Filter size={16} style={{ color: 'var(--text-muted)' }} />
            <select
              className="select-field"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              style={{ width: '160px' }}
            >
              <option value="">All Statuses</option>
              <option value="ACTIVE">Active</option>
              <option value="REVIEWED">Reviewed</option>
              <option value="ARCHIVED">Archived</option>
            </select>
          </div>
        </div>
      </div>

      {/* Cases List Content */}
      {loading ? (
        <LoadingSpinner message="Loading case records..." />
      ) : filteredCases.length > 0 ? (
        <CaseTable cases={filteredCases} />
      ) : (
        <EmptyState
          icon={FolderKanban}
          title="No Clinical Cases Found"
          description="No study records match the selected status or search filter."
          actionLabel="Ingest First Scan"
          onAction={() => window.location.href = '/cases/new'}
        />
      )}
    </div>
  );
}
