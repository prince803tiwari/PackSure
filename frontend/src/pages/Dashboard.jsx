import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ClipboardCheck,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Plus,
  ArrowRight,
  FileText,
  AlertCircle,
  Eye,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import StatCard from '../components/StatCard';
import InspectionTable from '../components/InspectionTable';
import { GroupedBarChart, DonutChart } from '../components/Charts';
import { DemoDataTag } from '../components/StatusBadge';
import { getInspectionHistory } from '../services/api';
import { MONTHLY_TRENDS, RECENT_ACTIVITY } from '../data/dummyData';

function ActivityIcon({ type }) {
  if (type === 'passed') {
    return (
      <div className="activity-icon" style={{ background: '#ecfdf5', color: '#047857' }}>
        <CheckCircle2 size={15} />
      </div>
    );
  }
  if (type === 'flagged') {
    return (
      <div className="activity-icon" style={{ background: '#fef2f2', color: '#b91c1c' }}>
        <AlertTriangle size={15} />
      </div>
    );
  }
  if (type === 'report') {
    return (
      <div className="activity-icon" style={{ background: '#ecfeff', color: '#0e7490' }}>
        <FileText size={15} />
      </div>
    );
  }
  return (
    <div className="activity-icon" style={{ background: '#fffbeb', color: '#b45309' }}>
      <Eye size={15} />
    </div>
  );
}

export default function Dashboard() {
  const [inspections, setInspections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        setLoading(true);
        const rows = await getInspectionHistory();
        if (active) setInspections(rows);
      } catch (err) {
        if (active) setError(err.message || 'Unable to load inspection data.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const totalCount = inspections.length;
  const compliantCount = inspections.filter((i) => i.status === 'Compliant').length;
  const flaggedCount = inspections.filter((i) => i.status === 'Potential Violation').length;
  const pendingCount = inspections.filter((i) => i.status === 'Pending Review').length;

  const statusSegments = [
    { label: 'Compliant', value: compliantCount, color: '#059669' },
    { label: 'Potential Violation', value: flaggedCount, color: '#dc2626' },
    { label: 'Pending Review', value: pendingCount, color: '#d97706' },
  ];

  return (
    <div>
      <PageHeader
        title="Inspection Dashboard"
        description="Central workspace for reviewing packaged product labels against Legal Metrology (Packaged Commodities) Rules, 2011."
        breadcrumbs={[{ label: 'PackSure' }, { label: 'Dashboard' }]}
        showDemoTag
        demoTagLabel="Sample Metrics"
        actions={
          <Link to="/inspection/new" className="btn btn-accent">
            <Plus size={16} />
            <span>New Inspection</span>
          </Link>
        }
      />

      <div className="demo-banner" role="note">
        <AlertCircle size={17} />
        <div>
          <strong>Demonstration Data Only:</strong> Figures, charts, and inspection
          records shown below are synthetic sample data loaded from{' '}
          <code>src/data/dummyData.js</code>. Actual OpenCV + PaddleOCR text extraction
          and compliance checking will be integrated from your Python backend.
        </div>
      </div>

      {/* KPI Cards */}
      <section className="stats-grid" aria-label="Inspection summary statistics">
        <StatCard
          label="Total Inspections"
          value={loading ? '—' : totalCount}
          icon={ClipboardCheck}
          tone="navy"
          note="Records in local demo dataset"
          tag="Demo"
        />
        <StatCard
          label="Compliant Products"
          value={loading ? '—' : compliantCount}
          icon={CheckCircle2}
          tone="success"
          note="Sample passed status entries"
          tag="Demo"
        />
        <StatCard
          label="Potential Violations"
          value={loading ? '—' : flaggedCount}
          icon={AlertTriangle}
          tone="danger"
          note="Sample items with flagged fields"
          tag="Demo"
        />
        <StatCard
          label="Pending Reviews"
          value={loading ? '—' : pendingCount}
          icon={Clock}
          tone="warning"
          note="Queued for manual verification"
          tag="Demo"
        />
      </section>

      {/* Charts Row */}
      <section className="grid-2-1">
        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">
                Compliance Overview
                <DemoDataTag label="Sample Data" />
              </h2>
              <span className="card-subtitle">
                Simulated 6-month breakdown of inspection outcomes
              </span>
            </div>
            <Link to="/analytics" className="btn btn-ghost btn-sm">
              <span>Full Analytics</span>
              <ArrowRight size={14} />
            </Link>
          </div>
          <div className="card-body">
            <GroupedBarChart data={MONTHLY_TRENDS} />
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">Status Distribution</h2>
              <span className="card-subtitle">Current demonstration dataset</span>
            </div>
          </div>
          <div className="card-body">
            {loading ? (
              <div className="loading-panel">
                <div className="spinner" />
                <span>Loading status summary…</span>
              </div>
            ) : (
              <DonutChart segments={statusSegments} centerLabel="Demo Items" />
            )}
          </div>
        </div>
      </section>

      {/* Recent Inspections & Activity */}
      <section className="grid-2-1">
        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">Recent Inspections</h2>
              <span className="card-subtitle">
                Latest demonstration inspection records
              </span>
            </div>
            <Link to="/history" className="btn btn-secondary btn-sm">
              <span>View All</span>
              <ArrowRight size={14} />
            </Link>
          </div>

          {error ? (
            <div className="card-body">
              <div className="upload-error-item">{error}</div>
            </div>
          ) : loading ? (
            <div className="loading-panel">
              <div className="spinner" />
              <span>Loading recent inspections…</span>
            </div>
          ) : (
            <InspectionTable inspections={inspections.slice(0, 5)} />
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">Recent Activity</h2>
              <span className="card-subtitle">Placeholder event log</span>
            </div>
          </div>
          <div className="activity-list">
            {RECENT_ACTIVITY.map((entry) => (
              <div key={entry.id} className="activity-item">
                <ActivityIcon type={entry.type} />
                <div className="activity-body">
                  <div className="activity-title">{entry.title}</div>
                  <div className="activity-meta">{entry.meta}</div>
                </div>
              </div>
            ))}
          </div>
          <div className="card-footer">
            <Link to="/inspection/new" className="btn btn-primary btn-sm" style={{ width: '100%' }}>
              <Plus size={15} />
              <span>Start New Product Inspection</span>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
