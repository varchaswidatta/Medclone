import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import React from 'react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { AuthGuard } from '../../components/auth/AuthGuard';
import * as AuthContextModule from '../../context/AuthContext';

describe('AuthGuard Component', () => {
  it('renders loading state when authentication is being checked', () => {
    vi.spyOn(AuthContextModule, 'useAuth').mockReturnValue({
      user: null,
      loading: true,
      isAuthenticated: false,
    });

    render(
      <MemoryRouter>
        <AuthGuard>
          <div>Protected Content</div>
        </AuthGuard>
      </MemoryRouter>
    );

    expect(screen.getByText(/Verifying clinician credentials/i)).toBeInTheDocument();
  });

  it('renders 403 unauthorized when role is insufficient for ADMIN route', () => {
    vi.spyOn(AuthContextModule, 'useAuth').mockReturnValue({
      user: { username: 'dr_smith', role: 'DOCTOR' },
      loading: false,
      isAuthenticated: true,
    });

    render(
      <MemoryRouter>
        <AuthGuard requiredRole="ADMIN">
          <div>Admin Only Content</div>
        </AuthGuard>
      </MemoryRouter>
    );

    expect(screen.getByText(/403 — Unauthorized Access/i)).toBeInTheDocument();
    expect(screen.queryByText(/Admin Only Content/i)).not.toBeInTheDocument();
  });

  it('renders protected content when user has required ADMIN role', () => {
    vi.spyOn(AuthContextModule, 'useAuth').mockReturnValue({
      user: { username: 'admin', role: 'ADMIN' },
      loading: false,
      isAuthenticated: true,
    });

    render(
      <MemoryRouter>
        <AuthGuard requiredRole="ADMIN">
          <div>Admin Only Content</div>
        </AuthGuard>
      </MemoryRouter>
    );

    expect(screen.getByText(/Admin Only Content/i)).toBeInTheDocument();
  });
});
