import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import React from 'react';
import { QuadCamViewer } from '../../components/studio/QuadCamViewer';

describe('QuadCamViewer Component', () => {
  const mockExplanation = {
    id: 'exp-123',
    visuals_base64: {
      input_scan_base64: 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
      local_cam_base64: 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
      global_cam_base64: 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
      fused_cam_base64: 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
    },
  };

  it('renders all 4 Quad-CAM panes', () => {
    render(<QuadCamViewer explanation={mockExplanation} />);
    expect(screen.getByText(/Original Medical Scan/i)).toBeInTheDocument();
    expect(screen.getByText(/Local Branch \(DiNA\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Global Branch \(KAN \/ E-MHSA\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Adaptive Fused CAM/i)).toBeInTheDocument();
  });

  it('renders attribution disclaimer banner', () => {
    render(<QuadCamViewer explanation={mockExplanation} />);
    expect(screen.getByText(/Attribution Disclaimer/i)).toBeInTheDocument();
  });
});
