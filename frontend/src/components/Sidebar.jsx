import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  ScanLine,
  History,
  FileText,
  BarChart3,
  Settings,
  LogOut,
  X,
} from 'lucide-react';
import { IS_MOCK_MODE } from '../services/api';

const PRIMARY_NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/inspection/new', label: 'New Inspection', icon: ScanLine },
  { to: '/history', label: 'Inspection History', icon: History },
  { to: '/reports', label: 'Reports', icon: FileText },
];

const SYSTEM_NAV = [
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function Sidebar({ isOpen, onClose, onLogoutClick }) {
  return (
    <>
      {isOpen && (
        <div
          className="sidebar-backdrop"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`sidebar ${isOpen ? 'is-open' : ''}`}
        aria-label="Primary navigation"
      >
        <div className="sidebar-brand">
          <img
            src="/packsure-mark.svg"
            alt="PackSure emblem"
            className="sidebar-brand-mark"
          />
          <div className="sidebar-brand-text">
            <span className="sidebar-brand-name">PackSure</span>
            <span className="sidebar-brand-sub">Legal Metrology Desk</span>
          </div>
          <button
            type="button"
            className="sidebar-close-btn"
            onClick={onClose}
            aria-label="Close navigation menu"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav">
          <div className="sidebar-section-label">Inspection Workflow</div>
          {PRIMARY_NAV.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={onClose}
              className={({ isActive }) =>
                `sidebar-link ${isActive ? 'active' : ''}`
              }
            >
              <Icon size={17} strokeWidth={1.9} />
              <span>{label}</span>
            </NavLink>
          ))}

          <div className="sidebar-section-label">Insights & System</div>
          {SYSTEM_NAV.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={onClose}
              className={({ isActive }) =>
                `sidebar-link ${isActive ? 'active' : ''}`
              }
            >
              <Icon size={17} strokeWidth={1.9} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-mode-card">
            <div className="sidebar-mode-title">
              <span className="sidebar-mode-dot" aria-hidden="true" />
              <span>{IS_MOCK_MODE ? 'Demo Frontend Mode' : 'Live API Mode'}</span>
            </div>
            <p className="sidebar-mode-desc">
              {IS_MOCK_MODE
                ? 'Mock data active. Python OpenCV + PaddleOCR backend not yet connected.'
                : 'Connected to configured VITE_API_BASE_URL.'}
            </p>
          </div>

          <button
            type="button"
            className="sidebar-logout-btn"
            onClick={onLogoutClick}
          >
            <LogOut size={16} />
            <span>Sign Out (Placeholder)</span>
          </button>
        </div>
      </aside>
    </>
  );
}
