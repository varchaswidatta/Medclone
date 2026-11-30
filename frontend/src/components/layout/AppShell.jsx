import React from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Navbar } from './Navbar';
import { Footer } from './Footer';

export function AppShell() {
  return (
    <div className="app-layout">
      <Sidebar />
      <div className="main-content">
        <Navbar />
        <main style={{ flex: 1, minHeight: 'calc(100vh - var(--header-height) - 40px)' }}>
          <Outlet />
        </main>
        <Footer />
      </div>
    </div>
  );
}
