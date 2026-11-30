import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import React from 'react';
import { FindingsCard } from '../../components/studio/FindingsCard';

describe('FindingsCard Component', () => {
  it('renders placeholder state when no prediction is provided', () => {
    render(<FindingsCard isPlaceholder={true} />);
    expect(screen.getByText(/Awaiting Scan Ingestion/i)).toBeInTheDocument();
  });

  it('renders predicted class and confidence correctly for Pneumonia', () => {
    const mockPrediction = {
      predicted_class_name: 'Pneumonia',
      confidence_score: 0.9425,
      probabilities: { Normal: 0.0575, Pneumonia: 0.9425 },
      model_version: 'MedViTV2-Adaptive-PneumoniaMNIST',
    };

    render(<FindingsCard prediction={mockPrediction} />);
    const pneumoniaElements = screen.getAllByText(/Pneumonia/i);
    expect(pneumoniaElements.length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('94.25%')).toBeInTheDocument();
    expect(screen.getByText(/Pathology Detected/i)).toBeInTheDocument();
  });

  it('renders normal / negative state correctly', () => {
    const mockPrediction = {
      predicted_class_name: 'Normal',
      confidence_score: 0.985,
      probabilities: { Normal: 0.985, Pneumonia: 0.015 },
      model_version: 'MedViTV2-Adaptive-PneumoniaMNIST',
    };

    render(<FindingsCard prediction={mockPrediction} />);
    const normalElements = screen.getAllByText(/Normal/i);
    expect(normalElements.length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('98.50%')).toBeInTheDocument();
    expect(screen.getByText(/Normal \/ Negative/i)).toBeInTheDocument();
  });
});
