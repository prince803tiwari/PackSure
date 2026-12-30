import React, { useEffect, useMemo, useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import {
  Download,
  Search,
  FileText,
  AlertCircle,
  Eye,
  Info,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import StatusBadge from '../components/StatusBadge';
import { getInspectionHistory, getInspectionReport, IS_MOCK_MODE } from '../services/api';
import { formatDate } from '../utils/formatters';
import { downloadDemoReportFile } from '../utils/reportExport';

export default function Reports() {
  const { showToast } = useOutletContext() || {};
  const [inspections, setInspections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [downloadingId, setDownloadingId] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        setLoading(true);
        setError('');
        const rows = await getInspectionHistory();
        if (active) setInspections(rows);
      } catch (err) {
        if (active) setError(err.message || 'Unable to load reports from backend.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return inspections.filter((item) => {
      const matchesSearch =
        !q ||
        item.id.toLowerCase().includes(q) ||
        item.productName.toLowerCase().includes(q);
      const matchesStatus = statusFilter === 'All' || item.status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [inspections, search, statusFilter]);

  async function handleDownload(inspection) {
    try {
      setDownloadingId(inspection.id);
      const result = await getInspectionReport(inspection.id);
      if (!IS_MOCK_MODE && result instanceof Blob) {
        const url = URL.createObjectURL(result);
        const link = document.createElement('a');
        link.href = url;
        link.download = `${inspection.id}-report.pdf`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        showToast?.(`Downloaded PDF report for ${inspection.id}.`);
      } else {
        downloadDemoReportFile(inspection);
        showToast?.(
          `Downloaded ${inspection.id}-DEMO-REPORT.txt (placeholder until backend PDF service is connected).`
        );
      }
    } catch (err) {
      showToast?.(err.message || 'Unable to download report.', 'error');
    } finally {
      setDownloadingId('');
    }
  }

  return (
    <div>
      <PageHeader
        title="Compliance Reports"
        description="Manage and export packaged product label inspection reports."
        breadcrumbs={[
          { label: 'Dashboard', to: '/dashboard' },
          { label: 'Reports' },
        ]}
        showDemoTag
        demoTagLabel="Placeholder Downloads"
      />

      <div className="info-banner" role="note">
        <Info size={17} />
        <div>
          <strong>Frontend Placeholder Export:</strong> While{' '}
          <code>VITE_USE_MOCK_API=true</code>, clicking the download button exports a
          clearly watermarked <code>.txt</code> demonstration summary. Once your Python
          backend implements <code>GET /inspections/:id/report</code> returning{' '}
          <code>application/pdf</code>, this button will download real PDF reports directly.
        </div>
      </div>

      <section className="card">
        <div className="filter-bar">
          <div className="search-input-wrap">
            <Search size={15} aria-hidden="true" />
            <input
              type="search"
              className="form-input search-input"
              placeholder="Search report by inspection ID or product name…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <select
            className="form-select filter-select"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Filter reports by compliance status"
          >
            <option value="All">All Statuses</option>
            <option value="Compliant">Compliant</option>
            <option value="Potential Violation">Potential Violation</option>
            <option value="Pending Review">Pending Review</option>
          </select>
        </div>

        {error ? (
          <div className="card-body">
            <div className="upload-error-item" role="alert">{error}</div>
          </div>
        ) : loading ? (
          <div className="loading-panel">
            <div className="spinner" />
            <span>Loading available reports…</span>
          </div>
        ) : filtered.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon">
              <FileText size={22} />
            </div>
            <div className="empty-state-title">No matching reports</div>
            <p className="empty-state-desc">
              Adjust your search text or status filter to view available demo reports.
            </p>
          </div>
        ) : (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Inspection ID</th>
                  <th>Product Name</th>
                  <th>Report Date</th>
                  <th>Compliance Status</th>
                  <th>Format</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <span className="table-id">{item.id}</span>
                    </td>
                    <td>
                      <div className="table-product-cell">
                        <span className="table-product-name">{item.productName}</span>
                        <span className="table-product-sub">{item.manufacturer}</span>
                      </div>
                    </td>
                    <td>{formatDate(item.date)}</td>
                    <td>
                      <StatusBadge status={item.status} />
                    </td>
                    <td>
                      <span className="badge badge-neutral">
                        {IS_MOCK_MODE ? 'Demo Summary (.txt)' : 'PDF'}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <div
                        style={{
                          display: 'inline-flex',
                          gap: '8px',
                          alignItems: 'center',
                        }}
                      >
                        <Link
                          to={`/inspection/${encodeURIComponent(item.id)}/results`}
                          className="btn btn-secondary btn-sm"
                        >
                          <Eye size={14} />
                          <span>Inspect</span>
                        </Link>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleDownload(item)}
                          disabled={
                            downloadingId === item.id ||
                            (!IS_MOCK_MODE && item.reportAvailable === false)
                          }
                          title={
                            !IS_MOCK_MODE && item.reportAvailable === false
                              ? 'Report is not yet available for this inspection.'
                              : undefined
                          }
                        >
                          <Download size={14} />
                          <span>
                            {downloadingId === item.id
                              ? 'Preparing…'
                              : IS_MOCK_MODE
                              ? 'Download PDF (Demo)'
                              : 'Download PDF'}
                          </span>
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div
          className="card-footer"
          style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', color: 'var(--color-text-muted)' }}
        >
          <AlertCircle size={14} />
          <span>
            Future backend integration hook: <code>getInspectionReport(id)</code> in{' '}
            <code>src/services/api.js</code>.
          </span>
        </div>
      </section>
    </div>
  );
}
