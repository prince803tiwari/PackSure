import React, { useState, useEffect } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Info } from 'lucide-react';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';

const ROUTE_TITLES = [
  { match: '/dashboard', title: 'Dashboard' },
  { match: '/inspection/new', title: 'New Inspection' },
  { match: '/processing', title: 'Inspection Processing (Demo)' },
  { match: '/results', title: 'Inspection Results' },
  { match: '/history', title: 'Inspection History' },
  { match: '/reports', title: 'Reports' },
  { match: '/analytics', title: 'Analytics' },
  { match: '/settings', title: 'Settings' },
];

function resolvePageTitle(pathname) {
  const found = ROUTE_TITLES.find((entry) => pathname.includes(entry.match));
  return found ? found.title : 'PackSure Console';
}

export default function DashboardLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [toast, setToast] = useState(null);
  const location = useLocation();

  const pageTitle = resolvePageTitle(location.pathname);

  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 3500);
    return () => clearTimeout(timer);
  }, [toast]);

  function handleLogoutPlaceholder() {
    setToast({
      message:
        'Sign-out is a frontend placeholder. Authentication is not connected in this minor project demo.',
    });
  }

  return (
    <div className="app-shell">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onLogoutClick={handleLogoutPlaceholder}
      />

      <div className="main-wrapper">
        <Navbar
          pageTitle={pageTitle}
          onMenuClick={() => setSidebarOpen(true)}
          onLogoutClick={handleLogoutPlaceholder}
        />

        <main className="page-content">
          <Outlet context={{ showToast: (message, tone = 'info') => setToast({ message, tone }) }} />
        </main>

        <footer className="app-footer">
          <span>
            PackSure — AI-Based Product Label Compliance Checking System (B.Tech Minor Project UI)
          </span>
          <span>
            Reference: Legal Metrology (Packaged Commodities) Rules, 2011 · Demonstration Frontend
          </span>
        </footer>
      </div>

      {toast && (
        <div
          className={`toast ${toast.tone === 'error' ? 'toast-error' : ''}`}
          role="status"
          aria-live="polite"
        >
          <Info size={16} style={{ flexShrink: 0 }} />
          <span>{toast.message}</span>
        </div>
      )}
    </div>
  );
}
