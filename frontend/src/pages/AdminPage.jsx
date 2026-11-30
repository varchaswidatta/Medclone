import React, { useState, useEffect, useCallback } from 'react';
import { adminService } from '../services/adminService';
import { studioService } from '../services/studioService';
import { AuditTable } from '../components/admin/AuditTable';
import { ModelCatalog } from '../components/admin/ModelCatalog';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorAlert } from '../components/common/ErrorAlert';
import { Button } from '../components/common/Button';
import { Badge } from '../components/common/Badge';
import { Shield, Cpu, RefreshCw, Activity } from 'lucide-react';

export function AdminPage() {
  const [activeTab, setActiveTab] = useState('audit');
  const [logs, setLogs] = useState([]);
  const [models, setModels] = useState([]);
  const [stats, setStats] = useState(null);
  const [readiness, setReadiness] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchAdminData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [logsResp, modelsResp, statsResp, readyResp] = await Promise.allSettled([
        adminService.getAuditLogs({ limit: 100 }),
        studioService.listModels(),
        studioService.getBenchmarkStats(),
        adminService.getReadiness(),
      ]);

      if (logsResp.status === 'fulfilled') setLogs(logsResp.value.items || []);
      if (modelsResp.status === 'fulfilled') setModels(modelsResp.value || []);
      if (statsResp.status === 'fulfilled') setStats(statsResp.value || null);
      if (readyResp.status === 'fulfilled') setReadiness(readyResp.value || null);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAdminData();
  }, [fetchAdminData]);

  return (
    <div className="page-container">
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-display)' }}>
            System Administration & Security Console
          </h1>
          <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
            Immutable audit logs, registered model registry, and infrastructure health
          </p>
        </div>

        <Button variant="secondary" icon={RefreshCw} onClick={fetchAdminData} loading={loading}>
          Refresh Telemetry
        </Button>
      </div>

      {error && <ErrorAlert error={error} onRetry={fetchAdminData} />}

      {/* Tabs */}
      <div className="tabs-container">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'audit' ? 'active' : ''}`}
          onClick={() => setActiveTab('audit')}
        >
          <Shield size={16} />
          <span>System Audit Trail ({logs.length})</span>
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'models' ? 'active' : ''}`}
          onClick={() => setActiveTab('models')}
        >
          <Cpu size={16} />
          <span>Model Registry & Checkpoints</span>
        </button>
      </div>

      {loading ? (
        <LoadingSpinner message="Querying administrative database..." size="lg" />
      ) : activeTab === 'audit' ? (
        <AuditTable logs={logs} />
      ) : (
        <ModelCatalog models={models} stats={stats} />
      )}
    </div>
  );
}
