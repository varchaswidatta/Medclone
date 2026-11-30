import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import React from 'react';
import { QualityCard } from '../../components/studio/QualityCard';

describe('QualityCard Component', () => {
  const mockQuality = {
    l2_norm_diff: 0.0125,
    laplacian_variance: 142.50,
    hfer_high_freq_ratio: 0.3842,
    quality_assessment: 'PRISTINE',
  };

  it('renders Laplacian variance and HFER spectral energy metrics', () => {
    render(<QualityCard quality={mockQuality} />);
    expect(screen.getByText('142.50')).toBeInTheDocument();
    expect(screen.getByText('0.3842')).toBeInTheDocument();
    expect(screen.getByText('0.0125')).toBeInTheDocument();
  });

  it('renders quality assessment badge', () => {
    render(<QualityCard quality={mockQuality} />);
    expect(screen.getByText(/Status: PRISTINE/i)).toBeInTheDocument();
  });
});
