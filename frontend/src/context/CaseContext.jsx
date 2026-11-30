import React, { createContext, useContext, useState, useCallback } from 'react';

const CaseContext = createContext(null);

export function CaseProvider({ children }) {
  const [activeCase, setActiveCase] = useState(null);
  const [activeUpload, setActiveUpload] = useState(null);
  const [activePrediction, setActivePrediction] = useState(null);
  const [activeExplanation, setActiveExplanation] = useState(null);
  const [activeReports, setActiveReports] = useState([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState(null);

  const resetActiveCase = useCallback(() => {
    setActiveCase(null);
    setActiveUpload(null);
    setActivePrediction(null);
    setActiveExplanation(null);
    setActiveReports([]);
    setAnalysisError(null);
  }, []);

  const value = {
    activeCase,
    setActiveCase,
    activeUpload,
    setActiveUpload,
    activePrediction,
    setActivePrediction,
    activeExplanation,
    setActiveExplanation,
    activeReports,
    setActiveReports,
    isAnalyzing,
    setIsAnalyzing,
    analysisError,
    setAnalysisError,
    resetActiveCase,
  };

  return <CaseContext.Provider value={value}>{children}</CaseContext.Provider>;
}

export function useCase() {
  const ctx = useContext(CaseContext);
  if (!ctx) {
    throw new Error('useCase must be used within a CaseProvider');
  }
  return ctx;
}
