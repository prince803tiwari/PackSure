import React from 'react';

export default function StatCard({
  label,
  value,
  icon: Icon,
  tone = 'navy',
  note,
  tag,
}) {
  const toneClass = `stat-icon-${tone}`;

  return (
    <article className="stat-card">
      <div className="stat-card-top">
        <span className="stat-label">{label}</span>
        {Icon && (
          <div className={`stat-icon ${toneClass}`} aria-hidden="true">
            <Icon size={18} strokeWidth={2} />
          </div>
        )}
      </div>

      <div className="stat-value">{value}</div>

      <div className="stat-meta">
        <span className="stat-note">{note}</span>
        {tag && <span className="demo-tag">{tag}</span>}
      </div>
    </article>
  );
}
