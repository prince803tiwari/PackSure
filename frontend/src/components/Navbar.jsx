import React, { useState, useRef, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Menu,
  Bell,
  ChevronDown,
  User,
  Settings,
  LogOut,
  AlertCircle,
} from 'lucide-react';
import { DEMO_USER, INITIAL_NOTIFICATIONS } from '../data/dummyData';
import { getInitials } from '../utils/formatters';
import { IS_MOCK_MODE } from '../services/api';

export default function Navbar({ pageTitle, onMenuClick, onLogoutClick }) {
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifications, setNotifications] = useState(INITIAL_NOTIFICATIONS);

  const notifRef = useRef(null);
  const profileRef = useRef(null);

  const unreadCount = notifications.filter((item) => item.unread).length;

  useEffect(() => {
    function handleClickOutside(event) {
      if (notifRef.current && !notifRef.current.contains(event.target)) {
        setNotifOpen(false);
      }
      if (profileRef.current && !profileRef.current.contains(event.target)) {
        setProfileOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  function markAllRead() {
    setNotifications((prev) => prev.map((item) => ({ ...item, unread: false })));
  }

  return (
    <header className="navbar">
      <div className="navbar-left">
        <button
          type="button"
          className="mobile-menu-btn"
          onClick={onMenuClick}
          aria-label="Open navigation menu"
        >
          <Menu size={19} />
        </button>

        <div className="navbar-context">
          <span className="navbar-title">{pageTitle}</span>
          <span className="navbar-subtitle">
            Packaged Commodities Rules, 2011 · Inspection Portal
          </span>
        </div>
      </div>

      <div className="navbar-right">
        {IS_MOCK_MODE && (
          <span
            className="env-pill"
            title="Using sample mock data from src/data/dummyData.js"
          >
            <AlertCircle size={13} />
            Demo Data Mode
          </span>
        )}

        {/* Notifications Menu */}
        <div className="popover-anchor" ref={notifRef}>
          <button
            type="button"
            className="navbar-icon-btn"
            onClick={() => {
              setNotifOpen((open) => !open);
              setProfileOpen(false);
            }}
            aria-label={`Notifications (${unreadCount} unread)`}
            aria-expanded={notifOpen}
          >
            <Bell size={18} />
            {unreadCount > 0 && (
              <span className="notification-dot" aria-hidden="true" />
            )}
          </button>

          {notifOpen && (
            <div className="popover-menu" role="region" aria-label="Notifications">
              <div className="popover-header">
                <span>Notifications ({unreadCount})</span>
                {unreadCount > 0 && (
                  <button
                    type="button"
                    className="popover-link-btn"
                    onClick={markAllRead}
                  >
                    Mark all read
                  </button>
                )}
              </div>
              {notifications.map((item) => (
                <div
                  key={item.id}
                  className={`notification-item ${item.unread ? 'unread' : ''}`}
                >
                  <span className="notification-item-title">{item.title}</span>
                  <span className="notification-item-desc">{item.description}</span>
                  <span className="notification-item-time">{item.time}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="navbar-divider" aria-hidden="true" />

        {/* Profile Menu */}
        <div className="popover-anchor" ref={profileRef}>
          <button
            type="button"
            className="profile-trigger"
            onClick={() => {
              setProfileOpen((open) => !open);
              setNotifOpen(false);
            }}
            aria-expanded={profileOpen}
            aria-label="Open user profile menu"
          >
            <div className="profile-avatar" aria-hidden="true">
              {getInitials(DEMO_USER.name)}
            </div>
            <div className="profile-meta">
              <span className="profile-name">{DEMO_USER.name}</span>
              <span className="profile-role">{DEMO_USER.role}</span>
            </div>
            <ChevronDown size={15} color="#64748b" />
          </button>

          {profileOpen && (
            <div className="popover-menu popover-menu-sm" role="menu">
              <div className="popover-header">
                <span style={{ fontSize: '12px', color: '#475569' }}>
                  {DEMO_USER.employeeId} (Demo)
                </span>
              </div>
              <Link
                to="/settings"
                className="popover-item"
                role="menuitem"
                onClick={() => setProfileOpen(false)}
              >
                <User size={15} />
                <span>Profile Overview</span>
              </Link>
              <Link
                to="/settings"
                className="popover-item"
                role="menuitem"
                onClick={() => setProfileOpen(false)}
              >
                <Settings size={15} />
                <span>Preferences</span>
              </Link>
              <button
                type="button"
                className="popover-item danger"
                role="menuitem"
                onClick={() => {
                  setProfileOpen(false);
                  onLogoutClick();
                }}
              >
                <LogOut size={15} />
                <span>Sign Out (Placeholder)</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
