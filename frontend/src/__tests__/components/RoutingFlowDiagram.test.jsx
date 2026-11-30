import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import React from 'react';
import { RoutingFlowDiagram } from '../../components/studio/RoutingFlowDiagram';

describe('RoutingFlowDiagram Component', () => {
  it('renders all 5 pipeline architecture steps', () => {
    render(<RoutingFlowDiagram alpha={0.503} beta={0.497} />);
    expect(screen.getByText(/1\. Standardized Scan/i)).toBeInTheDocument();
    expect(screen.getByText(/2\. Degradation Representation/i)).toBeInTheDocument();
    expect(screen.getByText(/3\. Dual-Branch Processing/i)).toBeInTheDocument();
    expect(screen.getByText(/4\. Adaptive Router/i)).toBeInTheDocument();
    expect(screen.getByText(/5\. Fused Representation/i)).toBeInTheDocument();
  });

  it('displays accurate alpha and beta gating values', () => {
    render(<RoutingFlowDiagram alpha={0.503} beta={0.497} />);
    expect(screen.getByText(/α=0\.503 \| β=0\.497/i)).toBeInTheDocument();
  });
});
