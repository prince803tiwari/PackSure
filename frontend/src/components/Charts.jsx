import React, { useState } from 'react';

/**
 * Pure SVG + CSS chart components (zero third-party charting library dependency).
 * Built strictly for displaying clearly labelled demonstration analytics data.
 */

export function GroupedBarChart({
  data = [],
  height = 230,
  series = [
    { key: 'compliant', label: 'Compliant', color: '#059669' },
    { key: 'flagged', label: 'Flagged', color: '#dc2626' },
    { key: 'review', label: 'Pending Review', color: '#d97706' },
  ],
  labelKey = 'month',
}) {
  const [hovered, setHovered] = useState(null);

  const width = 560;
  const padLeft = 36;
  const padRight = 14;
  const padTop = 16;
  const padBottom = 30;
  const innerW = width - padLeft - padRight;
  const innerH = height - padTop - padBottom;

  const maxVal = Math.max(
    4,
    ...data.flatMap((row) => series.map((s) => Number(row[s.key]) || 0))
  );
  const yMax = Math.ceil(maxVal / 5) * 5;
  const yTicks = [0, Math.round(yMax * 0.25), Math.round(yMax * 0.5), Math.round(yMax * 0.75), yMax];

  const groupW = innerW / Math.max(1, data.length);
  const barW = Math.min(18, (groupW * 0.68) / series.length);
  const gap = 4;
  const totalBarsW = barW * series.length + gap * (series.length - 1);

  return (
    <div className="chart-container">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="chart-svg"
        role="img"
        aria-label="Grouped bar chart of demonstration inspection data"
      >
        {/* Grid lines */}
        {yTicks.map((tick) => {
          const y = padTop + innerH - (tick / yMax) * innerH;
          return (
            <g key={tick}>
              <line
                x1={padLeft}
                y1={y}
                x2={width - padRight}
                y2={y}
                stroke="#e2e8f0"
                strokeDasharray={tick === 0 ? undefined : '3 3'}
              />
              <text
                x={padLeft - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#64748b"
              >
                {tick}
              </text>
            </g>
          );
        })}

        {/* Bars */}
        {data.map((row, groupIdx) => {
          const groupX = padLeft + groupIdx * groupW;
          const startX = groupX + (groupW - totalBarsW) / 2;
          return (
            <g key={row[labelKey]}>
              {series.map((s, sIdx) => {
                const val = Number(row[s.key]) || 0;
                const barH = (val / yMax) * innerH;
                const x = startX + sIdx * (barW + gap);
                const y = padTop + innerH - barH;
                return (
                  <rect
                    key={s.key}
                    x={x}
                    y={y}
                    width={barW}
                    height={Math.max(2, barH)}
                    rx="2"
                    fill={s.color}
                    opacity={
                      hovered && (hovered.group !== groupIdx || hovered.series !== s.key)
                        ? 0.55
                        : 1
                    }
                    style={{ transition: 'opacity 140ms ease', cursor: 'pointer' }}
                    onMouseEnter={() =>
                      setHovered({
                        group: groupIdx,
                        series: s.key,
                        label: `${row[labelKey]} · ${s.label}: ${val} (demo)`,
                        leftPct: ((x + barW / 2) / width) * 100,
                        topPct: (y / height) * 100,
                      })
                    }
                    onMouseLeave={() => setHovered(null)}
                  />
                );
              })}
              <text
                x={groupX + groupW / 2}
                y={height - 10}
                textAnchor="middle"
                fontSize="11"
                fill="#475569"
              >
                {row[labelKey]}
              </text>
            </g>
          );
        })}
      </svg>

      {hovered && (
        <div
          className="chart-tooltip"
          style={{ left: `${hovered.leftPct}%`, top: `${hovered.topPct}%` }}
        >
          {hovered.label}
        </div>
      )}

      <div className="chart-legend">
        {series.map((s) => (
          <div key={s.key} className="chart-legend-item">
            <span className="chart-swatch" style={{ backgroundColor: s.color }} />
            <span>{s.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function TrendLineChart({ data = [], valueKey = 'total', labelKey = 'month', color = '#0891b2', height = 220 }) {
  const [activeIdx, setActiveIdx] = useState(null);

  const width = 560;
  const padLeft = 36;
  const padRight = 18;
  const padTop = 18;
  const padBottom = 30;
  const innerW = width - padLeft - padRight;
  const innerH = height - padTop - padBottom;

  const maxVal = Math.max(5, ...data.map((d) => Number(d[valueKey]) || 0));
  const yMax = Math.ceil(maxVal / 10) * 10;
  const yTicks = [0, Math.round(yMax * 0.25), Math.round(yMax * 0.5), Math.round(yMax * 0.75), yMax];

  const points = data.map((d, idx) => {
    const x =
      padLeft +
      (data.length > 1 ? (idx / (data.length - 1)) * innerW : innerW / 2);
    const val = Number(d[valueKey]) || 0;
    const y = padTop + innerH - (val / yMax) * innerH;
    return { x, y, val, label: d[labelKey] };
  });

  const linePath = points
    .map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${p.x} ${p.y}`)
    .join(' ');
  const areaPath = points.length
    ? `${linePath} L ${points[points.length - 1].x} ${padTop + innerH} L ${points[0].x} ${padTop + innerH} Z`
    : '';

  return (
    <div className="chart-container">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="chart-svg"
        role="img"
        aria-label="Trend line chart of demonstration inspections over time"
      >
        {yTicks.map((tick) => {
          const y = padTop + innerH - (tick / yMax) * innerH;
          return (
            <g key={tick}>
              <line
                x1={padLeft}
                y1={y}
                x2={width - padRight}
                y2={y}
                stroke="#e2e8f0"
                strokeDasharray={tick === 0 ? undefined : '3 3'}
              />
              <text
                x={padLeft - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#64748b"
              >
                {tick}
              </text>
            </g>
          );
        })}

        {areaPath && <path d={areaPath} fill={color} fillOpacity="0.1" />}
        {linePath && (
          <path
            d={linePath}
            fill="none"
            stroke={color}
            strokeWidth="2.5"
            strokeLinejoin="round"
            strokeLinecap="round"
          />
        )}

        {points.map((p, idx) => (
          <g key={p.label}>
            <circle
              cx={p.x}
              cy={p.y}
              r={activeIdx === idx ? 6 : 4}
              fill="#ffffff"
              stroke={color}
              strokeWidth="2.5"
              style={{ cursor: 'pointer', transition: 'r 120ms ease' }}
              onMouseEnter={() => setActiveIdx(idx)}
              onMouseLeave={() => setActiveIdx(null)}
            />
            <text
              x={p.x}
              y={height - 10}
              textAnchor="middle"
              fontSize="11"
              fill="#475569"
            >
              {p.label}
            </text>
          </g>
        ))}
      </svg>

      {activeIdx !== null && points[activeIdx] && (
        <div
          className="chart-tooltip"
          style={{
            left: `${(points[activeIdx].x / width) * 100}%`,
            top: `${(points[activeIdx].y / height) * 100}%`,
          }}
        >
          {points[activeIdx].label}: {points[activeIdx].val} inspections (demo)
        </div>
      )}
    </div>
  );
}

export function DonutChart({ segments = [], centerLabel = 'Total', size = 164 }) {
  const total = segments.reduce((sum, seg) => sum + seg.value, 0);
  const strokeWidth = 22;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;

  let cumulativeOffset = 0;

  return (
    <div className="donut-layout">
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        role="img"
        aria-label="Inspection status distribution donut chart"
      >
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth={strokeWidth}
        />
        {total > 0 &&
          segments.map((seg) => {
            const pct = seg.value / total;
            const dashLength = pct * circumference;
            const offset = cumulativeOffset;
            cumulativeOffset += dashLength;
            return (
              <circle
                key={seg.label}
                cx={size / 2}
                cy={size / 2}
                r={radius}
                fill="none"
                stroke={seg.color}
                strokeWidth={strokeWidth}
                strokeDasharray={`${dashLength} ${circumference - dashLength}`}
                strokeDashoffset={-offset}
                transform={`rotate(-90 ${size / 2} ${size / 2})`}
              />
            );
          })}
        <text
          x="50%"
          y="47%"
          textAnchor="middle"
          fontSize="24"
          fontWeight="700"
          fill="#0f172a"
        >
          {total}
        </text>
        <text
          x="50%"
          y="60%"
          textAnchor="middle"
          fontSize="11"
          fill="#64748b"
        >
          {centerLabel}
        </text>
      </svg>

      <div className="donut-stats">
        {segments.map((seg) => {
          const pct = total > 0 ? Math.round((seg.value / total) * 100) : 0;
          return (
            <div key={seg.label} className="donut-stat-row">
              <div className="donut-stat-label">
                <span
                  className="chart-swatch"
                  style={{ backgroundColor: seg.color }}
                />
                <span>{seg.label}</span>
              </div>
              <span className="donut-stat-val">
                {seg.value} ({pct}%)
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function HorizontalBarList({ items = [] }) {
  const maxVal = Math.max(1, ...items.map((item) => item.count));

  return (
    <div className="hbar-list">
      {items.map((item) => {
        const pct = Math.round((item.count / maxVal) * 100);
        return (
          <div key={item.label} className="hbar-item">
            <div className="hbar-header">
              <span className="hbar-label">{item.label}</span>
              <span className="hbar-value">{item.count} flagged (demo)</span>
            </div>
            <div className="hbar-track">
              <div
                className="hbar-fill"
                style={{ width: `${pct}%`, backgroundColor: item.color }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
