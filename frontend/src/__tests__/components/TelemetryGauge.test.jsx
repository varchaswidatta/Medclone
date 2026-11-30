import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import React from 'react';
import { TelemetryGauge } from '../../components/studio/TelemetryGauge';

describe('TelemetryGauge Component', () => {
  const mockTelemetry = {
    stage1_alpha: 0.502,
    stage1_beta: 0.498,
    stage2_alpha: 0.501,
    stage2_beta: 0.499,
    stage3_alpha: 0.505,
    stage3_beta: 0.495,
    stage4_alpha: 0.503,
    stage4_beta: 0.497,
    mean_alpha: 0.5028,
    mean_beta: 0.4972,
    dominant_branch: 'local',
    routing_entropy_nats: 0.6931,
  };

  it('renders all 4 routing stages', () => {
    render(<TelemetryGauge telemetry={mockTelemetry} />);
    expect(screen.getByText(/Stage 1 \(Stem \/ High-Res\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Stage 2 \(Morphology\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Stage 3 \(Deep Features\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Stage 4 \(Semantic Fusion\)/i)).toBeInTheDocument();
  });

  it('displays dominant branch and routing entropy in nats', () => {
    render(<TelemetryGauge telemetry={mockTelemetry} />);
    expect(screen.getByText(/Entropy: 0.6931 nats/i)).toBeInTheDocument();
    expect(screen.getByText(/Dominant: LOCAL/i)).toBeInTheDocument();
  });

  it('preserves alpha + beta = 1.0 (100%) invariant in display', () => {
    render(<TelemetryGauge telemetry={mockTelemetry} />);
    expect(screen.getByText(/Local Branch \(DiNA\): 50.3%/i)).toBeInTheDocument();
    expect(screen.getByText(/Global Branch \(KAN\): 49.7%/i)).toBeInTheDocument();
  });
});
