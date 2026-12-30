import React from 'react';

const STATUS_STYLE_MAP = {
  compliant: 'badge-success',
  passed: 'badge-success',
  available: 'badge-success',
  'potential violation': 'badge-danger',
  flagged: 'badge-danger',
  'non-compliant': 'badge-danger',
  'pending review': 'badge-warning',
  'needs manual review': 'badge-warning',
  pending: 'badge-warning',
  processing: 'badge-info',
  draft: 'badge-neutral',
};

export function StatusBadge({ status, showDot = true }) {
  const normalized = String(status || '').trim().toLowerCase();
  const variantClass = STATUS_STYLE_MAP[normalized] || 'badge-neutral';

  return (
    <span className={`badge ${variantClass}`}>
      {showDot && <span className="badge-dot" aria-hidden="true" />}
      {status || 'Unknown'}
    </span>
  );
}

export function DemoDataTag({ label = 'Demonstration Data' }) {
  return <span className="demo-tag">{label}</span>;
}

export default StatusBadge;
