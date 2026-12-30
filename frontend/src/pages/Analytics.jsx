import React from 'react';
import { AlertCircle, TrendingUp, ShieldAlert, CheckCircle2, Layers } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import StatCard from '../components/StatCard';
import { DemoDataTag } from '../components/StatusBadge';
import {
  TrendLineChart,
  GroupedBarChart,
  HorizontalBarList,
} from '../components/Charts';
import {
  MONTHLY_TRENDS,
  VIOLATION_CATEGORIES,
  CATEGORY_BREAKDOWN,
} from '../data/dummyData';

export default function Analytics() {
  const totalSample = MONTHLY_TRENDS.reduce((sum, m) => sum + m.total, 0);
  const compliantSample = MONTHLY_TRENDS.reduce((sum, m) => sum + m.compliant, 0);
  const flaggedSample = MONTHLY_TRENDS.reduce((sum, m) => sum + m.flagged, 0);
  const compliantPct = totalSample
    ? `${Math.round((compliantSample / totalSample) * 100)}%`
    : '0%';

  return (
    <div>
      <PageHeader
        title="Compliance Analytics"
        description="Illustrative trends, category breakdowns, and frequently flagged declaration types."
        breadcrumbs={[
          { label: 'Dashboard', to: '/dashboard' },
          { label: 'Analytics' },
        ]}
        showDemoTag
        demoTagLabel="Synthetic Sample Data"
      />

      <div className="demo-banner" role="note">
        <AlertCircle size={17} />
        <div>
          <strong>Sample Charts Only:</strong> All series and percentages below are
          synthetic placeholder datasets from <code>src/data/dummyData.js</code> to
          demonstrate the analytics UI layout. They do not represent actual regulatory
          inspection statistics.
        </div>
      </div>

      {/* Summary Metrics */}
      <section className="stats-grid">
        <StatCard
          label="6-Month Total (Demo)"
          value={totalSample}
          icon={Layers}
          tone="navy"
          note="Sum of sample monthly series"
          tag="Sample"
        />
        <StatCard
          label="Simulated Pass Rate"
          value={compliantPct}
          icon={CheckCircle2}
          tone="success"
          note="Based on demo trend figures"
          tag="Sample"
        />
        <StatCard
          label="Flagged Instances (Demo)"
          value={flaggedSample}
          icon={ShieldAlert}
          tone="danger"
          note="Across Jul–Dec sample window"
          tag="Sample"
        />
        <StatCard
          label="Peak Month (Demo)"
          value="Dec (36)"
          icon={TrendingUp}
          tone="warning"
          note="Illustrative volume trend"
          tag="Sample"
        />
      </section>

      {/* Row 1: Trend Line + Compliant vs Flagged */}
      <section className="grid-2">
        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">
                Total Inspections Over Time
                <DemoDataTag label="Sample" />
              </h2>
              <span className="card-subtitle">
                Monthly volume trend (placeholder series)
              </span>
            </div>
          </div>
          <div className="card-body">
            <TrendLineChart data={MONTHLY_TRENDS} valueKey="total" labelKey="month" />
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">
                Compliant vs Flagged Products
                <DemoDataTag label="Sample" />
              </h2>
              <span className="card-subtitle">
                Monthly comparison across outcome states
              </span>
            </div>
          </div>
          <div className="card-body">
            <GroupedBarChart
              data={MONTHLY_TRENDS}
              series={[
                { key: 'compliant', label: 'Compliant', color: '#059669' },
                { key: 'flagged', label: 'Flagged', color: '#dc2626' },
              ]}
            />
          </div>
        </div>
      </section>

      {/* Row 2: Violation Categories + Category Breakdown */}
      <section className="grid-2">
        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">
                Violation Categories
                <DemoDataTag label="Sample" />
              </h2>
              <span className="card-subtitle">
                Illustrative frequency of flagged label declaration types
              </span>
            </div>
          </div>
          <div className="card-body">
            <HorizontalBarList items={VIOLATION_CATEGORIES} />
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">
                Inspection Trends by Category
                <DemoDataTag label="Sample" />
              </h2>
              <span className="card-subtitle">
                Simulated outcomes grouped by commodity category
              </span>
            </div>
          </div>
          <div className="card-body">
            <GroupedBarChart
              data={CATEGORY_BREAKDOWN}
              labelKey="category"
              series={[
                { key: 'compliant', label: 'Compliant', color: '#0f213a' },
                { key: 'flagged', label: 'Flagged', color: '#0891b2' },
              ]}
            />
          </div>
        </div>
      </section>
    </div>
  );
}
