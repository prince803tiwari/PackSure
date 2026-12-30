import React, { useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { User, Sliders, Bell, Server, Save, AlertCircle } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import { DEMO_USER } from '../data/dummyData';
import { API_BASE_URL, IS_MOCK_MODE } from '../services/api';

const TABS = [
  { id: 'profile', label: 'User Profile', icon: User },
  { id: 'preferences', label: 'Application Preferences', icon: Sliders },
  { id: 'notifications', label: 'Notification Preferences', icon: Bell },
  { id: 'backend', label: 'API Integration Info', icon: Server },
];

export default function Settings() {
  const { showToast } = useOutletContext() || {};
  const [activeTab, setActiveTab] = useState('profile');

  const [profile, setProfile] = useState({
    name: DEMO_USER.name,
    role: DEMO_USER.role,
    department: DEMO_USER.department,
    email: DEMO_USER.email,
    location: DEMO_USER.location,
  });

  const [appPrefs, setAppPrefs] = useState({
    showDemoBadges: true,
    autoOpenResultsAfterDemo: false,
    defaultCategory: 'Packaged Food & Beverages',
    dateFormat: 'DD MMM YYYY',
    requireManualFontReview: true,
  });

  const [notifPrefs, setNotifPrefs] = useState({
    flaggedAlerts: true,
    reportReady: true,
    backendHealth: true,
    weeklyDigest: false,
  });

  function handleSave(sectionLabel) {
    showToast?.(
      `${sectionLabel} saved in local UI state only (no real backend account configured).`
    );
  }

  return (
    <div>
      <PageHeader
        title="Settings"
        description="Manage local interface preferences, profile display fields, and inspect Python API configuration."
        breadcrumbs={[
          { label: 'Dashboard', to: '/dashboard' },
          { label: 'Settings' },
        ]}
        showDemoTag
        demoTagLabel="Local UI Only"
      />

      <div className="demo-banner" role="note">
        <AlertCircle size={17} />
        <div>
          <strong>No Authentication Backend:</strong> Profile and preference controls on
          this page update local React component state for demonstration purposes only.
        </div>
      </div>

      {/* Tabs */}
      <div className="settings-tabs" role="tablist" aria-label="Settings sections">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            role="tab"
            aria-selected={activeTab === id}
            className={`settings-tab ${activeTab === id ? 'active' : ''}`}
            onClick={() => setActiveTab(id)}
          >
            <Icon size={15} />
            <span>{label}</span>
          </button>
        ))}
      </div>

      {/* Profile Tab */}
      {activeTab === 'profile' && (
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">Inspector Profile (Demo Placeholder)</h2>
              <span className="card-subtitle">
                Employee ID: {DEMO_USER.employeeId}
              </span>
            </div>
          </div>
          <div className="card-body">
            <div className="form-grid">
              <div className="form-group">
                <label htmlFor="prof-name" className="form-label">
                  Full Name
                </label>
                <input
                  id="prof-name"
                  className="form-input"
                  value={profile.name}
                  onChange={(e) => setProfile({ ...profile, name: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label htmlFor="prof-role" className="form-label">
                  Role / Designation
                </label>
                <input
                  id="prof-role"
                  className="form-input"
                  value={profile.role}
                  onChange={(e) => setProfile({ ...profile, role: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label htmlFor="prof-email" className="form-label">
                  Email Address
                </label>
                <input
                  id="prof-email"
                  type="email"
                  className="form-input"
                  value={profile.email}
                  onChange={(e) => setProfile({ ...profile, email: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label htmlFor="prof-location" className="form-label">
                  Regional Desk
                </label>
                <input
                  id="prof-location"
                  className="form-input"
                  value={profile.location}
                  onChange={(e) => setProfile({ ...profile, location: e.target.value })}
                />
              </div>
              <div className="form-group full-width">
                <label htmlFor="prof-dept" className="form-label">
                  Department
                </label>
                <input
                  id="prof-dept"
                  className="form-input"
                  value={profile.department}
                  onChange={(e) => setProfile({ ...profile, department: e.target.value })}
                />
              </div>
            </div>
          </div>
          <div className="card-footer" style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => handleSave('Profile settings')}
            >
              <Save size={15} />
              <span>Save Profile (Local Demo)</span>
            </button>
          </div>
        </section>
      )}

      {/* Application Preferences Tab */}
      {activeTab === 'preferences' && (
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">Application Preferences</h2>
              <span className="card-subtitle">
                Display and workflow defaults for the inspection portal
              </span>
            </div>
          </div>
          <div className="card-body">
            <div className="toggle-row">
              <div>
                <div className="toggle-title">Show Demonstration Data Badges</div>
                <div className="toggle-desc">
                  Display explicit warning tags whenever mock records are active.
                </div>
              </div>
              <label className="switch">
                <input
                  type="checkbox"
                  checked={appPrefs.showDemoBadges}
                  onChange={(e) =>
                    setAppPrefs({ ...appPrefs, showDemoBadges: e.target.checked })
                  }
                />
                <span className="switch-slider" />
              </label>
            </div>

            <div className="toggle-row">
              <div>
                <div className="toggle-title">Require Manual Font Size Review Flag</div>
                <div className="toggle-desc">
                  Mark Rule 7 font height checks as manual review until calibrated OpenCV measurements are connected.
                </div>
              </div>
              <label className="switch">
                <input
                  type="checkbox"
                  checked={appPrefs.requireManualFontReview}
                  onChange={(e) =>
                    setAppPrefs({
                      ...appPrefs,
                      requireManualFontReview: e.target.checked,
                    })
                  }
                />
                <span className="switch-slider" />
              </label>
            </div>

            <div className="form-grid" style={{ marginTop: '18px' }}>
              <div className="form-group">
                <label htmlFor="pref-date" className="form-label">
                  Display Date Format
                </label>
                <select
                  id="pref-date"
                  className="form-select"
                  value={appPrefs.dateFormat}
                  onChange={(e) =>
                    setAppPrefs({ ...appPrefs, dateFormat: e.target.value })
                  }
                >
                  <option value="DD MMM YYYY">DD MMM YYYY (28 Dec 2026)</option>
                  <option value="DD/MM/YYYY">DD/MM/YYYY (28/12/2026)</option>
                  <option value="YYYY-MM-DD">YYYY-MM-DD (2026-12-28)</option>
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="pref-cat" className="form-label">
                  Default Product Category
                </label>
                <select
                  id="pref-cat"
                  className="form-select"
                  value={appPrefs.defaultCategory}
                  onChange={(e) =>
                    setAppPrefs({ ...appPrefs, defaultCategory: e.target.value })
                  }
                >
                  <option>Packaged Food & Beverages</option>
                  <option>Personal Care & Cosmetics</option>
                  <option>Household Cleaning Products</option>
                  <option>Spices & Dry Grocery</option>
                </select>
              </div>
            </div>
          </div>
          <div className="card-footer" style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => handleSave('Application preferences')}
            >
              <Save size={15} />
              <span>Save Preferences</span>
            </button>
          </div>
        </section>
      )}

      {/* Notifications Tab */}
      {activeTab === 'notifications' && (
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">Notification Preferences</h2>
              <span className="card-subtitle">
                Placeholder notification toggles (no emails or push messages are sent)
              </span>
            </div>
          </div>
          <div className="card-body">
            {[
              {
                key: 'flaggedAlerts',
                title: 'Flagged Declaration Alerts',
                desc: 'Highlight inspections that contain one or more potential violations.',
              },
              {
                key: 'reportReady',
                title: 'Report Generation Updates',
                desc: 'Notify when backend PDF compliance reports finish rendering.',
              },
              {
                key: 'backendHealth',
                title: 'Python API Connection Warnings',
                desc: 'Show status reminders when running in frontend mock data mode.',
              },
              {
                key: 'weeklyDigest',
                title: 'Weekly Summary Digest (Placeholder)',
                desc: 'Reserved for future email summary integration.',
              },
            ].map((item) => (
              <div key={item.key} className="toggle-row">
                <div>
                  <div className="toggle-title">{item.title}</div>
                  <div className="toggle-desc">{item.desc}</div>
                </div>
                <label className="switch">
                  <input
                    type="checkbox"
                    checked={notifPrefs[item.key]}
                    onChange={(e) =>
                      setNotifPrefs({ ...notifPrefs, [item.key]: e.target.checked })
                    }
                  />
                  <span className="switch-slider" />
                </label>
              </div>
            ))}
          </div>
          <div className="card-footer" style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => handleSave('Notification preferences')}
            >
              <Save size={15} />
              <span>Save Notifications</span>
            </button>
          </div>
        </section>
      )}

      {/* API Integration Tab */}
      {activeTab === 'backend' && (
        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">Python Backend Integration Reference</h2>
              <span className="card-subtitle">
                Configure these environment variables inside <code>frontend/.env</code>
              </span>
            </div>
            <span className={`badge ${IS_MOCK_MODE ? 'badge-warning' : 'badge-success'}`}>
              {IS_MOCK_MODE ? 'Mock Mode Active' : 'Live API Mode'}
            </span>
          </div>
          <div className="card-body stack-20">
            <div className="quick-summary-list">
              <div className="quick-summary-row">
                <span>Configured VITE_API_BASE_URL</span>
                <strong className="table-id">
                  {API_BASE_URL || 'Not configured (set VITE_API_BASE_URL)'}
                </strong>
              </div>
              <div className="quick-summary-row">
                <span>Active API Mode</span>
                <strong>{IS_MOCK_MODE ? 'Mock Data (VITE_USE_MOCK_API=true)' : 'Live HTTP'}</strong>
              </div>
              <div className="quick-summary-row">
                <span>Integration File</span>
                <strong className="table-id">src/services/api.js</strong>
              </div>
            </div>

            <pre className="code-block">{`# frontend/.env (local dev) or Vercel Environment Variables (production)
VITE_API_BASE_URL=https://packsure-backend.vercel.app/api/v1
VITE_USE_MOCK_API=false

# Connected FastAPI Endpoints:
GET  /api/v1/health                   -> backend readiness check
POST /api/v1/inspections/upload       -> uploadInspectionImage()
POST /api/v1/inspections/start        -> startInspection()
GET  /api/v1/inspections/:id/status   -> getInspectionStatus()
GET  /api/v1/inspections/:id/results  -> getInspectionResults()
GET  /api/v1/inspections              -> getInspectionHistory()
GET  /api/v1/inspections/:id/report   -> getInspectionReport()`}</pre>
          </div>
        </section>
      )}
    </div>
  );
}
