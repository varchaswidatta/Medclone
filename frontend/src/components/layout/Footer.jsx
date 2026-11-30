import React from 'react';
import { ShieldAlert } from 'lucide-react';

export function Footer() {
  return (
    <footer className="safety-disclaimer">
      <ShieldAlert size={14} style={{ color: 'var(--color-amber)', flexShrink: 0 }} />
      <span>
        <strong>AI-Assisted Decision Support System</strong> — For Clinical Triage & Research Evaluation Only. Not a Standalone Diagnostic Device.
      </span>
    </footer>
  );
}
