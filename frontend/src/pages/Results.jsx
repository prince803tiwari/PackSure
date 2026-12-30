import React, { useEffect, useState } from 'react';
import { useParams, Link, useOutletContext } from 'react-router-dom';
import {
  AlertCircle,
  Download,
  ArrowLeft,
  Plus,
  MapPin,
  ImageOff,
  CheckCircle2,
  XCircle,
  Clock,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import StatusBadge, { DemoDataTag } from '../components/StatusBadge';
import { getInspectionResults, getInspectionReport, IS_MOCK_MODE } from '../services/api';
import { formatDate } from '../utils/formatters';
import { downloadDemoReportFile } from '../utils/reportExport';

const FIELD_LABELS = [
  { key: 'productName', label: 'Product Name' },
  { key: 'manufacturer', label: 'Manufacturer / Packer' },
  { key: 'netQuantity', label: 'Net Quantity' },
  { key: 'mrp', label: 'Maximum Retail Price (MRP)' },
  { key: 'mfgDate', label: 'Manufacturing / Packing Date' },
  { key: 'consumerCare', label: 'Consumer Care Details' },
  { key: 'otherDeclarations', label: 'Other Declarations', fullWidth: true },
];

function getCheckCardClass(status = '') {
  const s = status.toLowerCase();
  if (s === 'passed') return 'status-passed';
  if (s === 'flagged') return 'status-flagged';
  return 'status-review';
}

function getCheckSummaryIcon(status = '') {
  const s = status.toLowerCase();
  if (s === 'passed') return <CheckCircle2 size={16} color="#059669" />;
  if (s === 'flagged') return <XCircle size={16} color="#dc2626" />;
  return <Clock size={16} color="#d97706" />;
}

export default function Results() {
  const { id } = useParams();
  const { showToast } = useOutletContext() || {};

  const [inspection, setInspection] = useState(null);
  const [selectedImageIdx, setSelectedImageIdx] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        setLoading(true);
        setError('');
        const data = await getInspectionResults(id);
        if (active) {
          setInspection(data);
          setSelectedImageIdx(0);
        }
      } catch (err) {
        if (active) setError(err.message || 'Unable to load inspection results.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [id]);

  async function handleDownloadReport() {
    if (!inspection) return;
    try {
      setDownloading(true);
      const response = await getInspectionReport(inspection.id);
      if (!IS_MOCK_MODE && response instanceof Blob) {
        const url = URL.createObjectURL(response);
        const link = document.createElement('a');
        link.href = url;
        link.download = `${inspection.id}-report.pdf`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        showToast?.(`Downloaded report for ${inspection.id}.`);
      } else {
        downloadDemoReportFile(inspection);
        showToast?.(
          'Downloaded placeholder demonstration report (.txt). Real PDFs will come from your Python backend.'
        );
      }
    } catch (err) {
      showToast?.(err.message || 'Report download failed.', 'error');
    } finally {
      setDownloading(false);
    }
  }

  if (loading) {
    return (
      <div className="card">
        <div className="loading-panel">
          <div className="spinner" />
          <span>Loading inspection record {id}…</span>
        </div>
      </div>
    );
  }

  if (error || !inspection) {
    return (
      <div>
        <PageHeader
          title="Inspection Not Found"
          breadcrumbs={[
            { label: 'Dashboard', to: '/dashboard' },
            { label: 'History', to: '/history' },
            { label: id || 'Results' },
          ]}
        />
        <div className="card">
          <div className="empty-state">
            <div className="empty-state-icon">
              <AlertCircle size={22} />
            </div>
            <div className="empty-state-title">Could not load inspection results</div>
            <p className="empty-state-desc">
              {error || 'No record matched the requested inspection ID.'}
            </p>
            <div style={{ display: 'flex', gap: '10px', marginTop: '8px' }}>
              <Link to="/history" className="btn btn-secondary">
                <ArrowLeft size={15} />
                <span>Inspection History</span>
              </Link>
              <Link to="/inspection/new" className="btn btn-primary">
                <Plus size={15} />
                <span>New Inspection</span>
              </Link>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const images = inspection.images || [];
  const activeImage = images[selectedImageIdx] || null;
  const checks = inspection.complianceChecks || [];
  const passedCount = checks.filter((c) => c.status === 'Passed').length;
  const flaggedCount = checks.filter((c) => c.status === 'Flagged').length;
  const reviewCount = checks.filter((c) => c.status === 'Needs Manual Review').length;

  return (
    <div>
      <PageHeader
        title="Inspection Results"
        description={`Detailed review layout for ${inspection.productName}`}
        breadcrumbs={[
          { label: 'Dashboard', to: '/dashboard' },
          { label: 'History', to: '/history' },
          { label: inspection.id },
        ]}
        showDemoTag={Boolean(inspection.isMock || IS_MOCK_MODE)}
        demoTagLabel={inspection.isMock ? 'MOCK OCR DATA' : 'DEMONSTRATION DATA'}
        actions={
          <>
            <Link to="/history" className="btn btn-secondary">
              <ArrowLeft size={15} />
              <span>Back to History</span>
            </Link>
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleDownloadReport}
              disabled={downloading}
            >
              <Download size={15} />
              <span>
                {downloading
                  ? 'Preparing…'
                  : IS_MOCK_MODE
                  ? 'Download Demo Report'
                  : 'Download PDF'}
              </span>
            </button>
          </>
        }
      />

      <div className="demo-banner" role="note">
        <AlertCircle size={17} />
        <div>
          <strong>
            {inspection.isMock || IS_MOCK_MODE
              ? 'DEMONSTRATION / MOCK OCR DATA — Not a Legal Determination:'
              : 'Automated Assessment Disclaimer:'}
          </strong>{' '}
          {inspection.isMock || IS_MOCK_MODE
            ? 'All extracted fields, check statuses, explanations, and rule references displayed on this page are mock/illustrative outputs. Do not treat them as real OCR output or legally binding compliance verdicts.'
            : 'Automated OCR extractions and draft rule heuristics assist human reviewers and do not constitute legally binding determinations under the Legal Metrology (Packaged Commodities) Rules, 2011.'}
          {inspection.ocrEngine && (
            <span>
              {' '}Engine: <code>{inspection.ocrEngine}</code>
              {typeof inspection.ocrAverageConfidence === 'number' &&
                ` · Avg Confidence: ${(inspection.ocrAverageConfidence * 100).toFixed(1)}%`}
            </span>
          )}
        </div>
      </div>

      {/* Summary Card */}
      <section className="card" style={{ marginBottom: '20px' }}>
        <div className="card-header">
          <div className="card-title-group">
            <h2 className="card-title">Inspection Summary</h2>
            <span className="card-subtitle">
              {inspection.category} · {inspection.manufacturer}
            </span>
          </div>
          <StatusBadge status={inspection.status} />
        </div>
        <div className="card-body">
          <div className="summary-meta-grid">
            <div className="summary-meta-item">
              <span className="summary-meta-label">Inspection ID</span>
              <span className="summary-meta-value table-id">{inspection.id}</span>
            </div>
            <div className="summary-meta-item">
              <span className="summary-meta-label">Product Name</span>
              <span className="summary-meta-value">{inspection.productName}</span>
            </div>
            <div className="summary-meta-item">
              <span className="summary-meta-label">Inspection Date</span>
              <span className="summary-meta-value">{formatDate(inspection.date)}</span>
            </div>
            <div className="summary-meta-item">
              <span className="summary-meta-label">Reviewer</span>
              <span className="summary-meta-value">
                {inspection.reviewer || 'Unassigned'}
              </span>
            </div>
          </div>
          {inspection.description && (
            <div style={{ marginTop: '12px', fontSize: '12.5px', color: 'var(--color-text-secondary)' }}>
              <strong>Inspector Notes:</strong> {inspection.description}
            </div>
          )}
        </div>
        <div
          className="card-footer"
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '16px',
            fontSize: '12.5px',
          }}
        >
          <span style={{ color: 'var(--color-success-700)', fontWeight: 600 }}>
            {passedCount} Passed (Demo)
          </span>
          <span style={{ color: 'var(--color-danger-700)', fontWeight: 600 }}>
            {flaggedCount} Flagged (Demo)
          </span>
          <span style={{ color: 'var(--color-warning-700)', fontWeight: 600 }}>
            {reviewCount} Needs Manual Review (Demo)
          </span>
        </div>
      </section>

      {/* Product Image + Extracted Fields */}
      <section className="grid-1-1-5" style={{ alignItems: 'start' }}>
        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">Product Image</h2>
              <span className="card-subtitle">
                Uploaded photo or sample label mockup
              </span>
            </div>
          </div>
          <div className="card-body">
            {activeImage ? (
              <>
                <div className="product-image-stage">
                  <img
                    src={activeImage}
                    alt={`Product package preview ${selectedImageIdx + 1}`}
                  />
                </div>
                {images.length > 1 && (
                  <div className="thumb-strip" role="tablist" aria-label="Image views">
                    {images.map((src, idx) => (
                      <button
                        key={idx}
                        type="button"
                        role="tab"
                        aria-selected={idx === selectedImageIdx}
                        className={`thumb-strip-btn ${
                          idx === selectedImageIdx ? 'active' : ''
                        }`}
                        onClick={() => setSelectedImageIdx(idx)}
                      >
                        <img src={src} alt={`Thumbnail ${idx + 1}`} />
                      </button>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <div className="empty-state">
                <div className="empty-state-icon">
                  <ImageOff size={22} />
                </div>
                <div className="empty-state-title">No image available</div>
                <p className="empty-state-desc">
                  Upload a product image in New Inspection to preview it here.
                </p>
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">
                Extracted Information
                <DemoDataTag label="Placeholder" />
              </h2>
              <span className="card-subtitle">
                Fields that will be populated by PaddleOCR output from your Python API
              </span>
            </div>
          </div>
          <div className="card-body">
            <div className="extracted-fields-grid">
              {FIELD_LABELS.map(({ key, label, fullWidth }) => {
                const value = inspection.extractedInfo?.[key];
                const isPlaceholder =
                  !value ||
                  value.toLowerCase().includes('missing') ||
                  value.toLowerCase().includes('awaiting') ||
                  value.toLowerCase().includes('not detected');

                return (
                  <div
                    key={key}
                    className={`extracted-field ${fullWidth ? 'full-width' : ''}`}
                  >
                    <div className="extracted-field-label">{label}</div>
                    <div
                      className={`extracted-field-value ${
                        isPlaceholder ? 'is-missing' : ''
                      }`}
                    >
                      {value || 'Not available in placeholder record'}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Compliance Checks */}
      <section className="card">
        <div className="card-header">
          <div className="card-title-group">
            <h2 className="card-title">
              Compliance Checks
              <DemoDataTag label="DEMONSTRATION DATA" />
            </h2>
            <span className="card-subtitle">
              Placeholder rule cards mapped to Legal Metrology (Packaged Commodities)
              Rules, 2011 categories
            </span>
          </div>
        </div>
        <div className="card-body">
          <div className="checks-grid">
            {checks.map((check) => (
              <article
                key={check.id}
                className={`check-card ${getCheckCardClass(check.status)}`}
              >
                <div className="check-card-header">
                  <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}>
                    <span style={{ marginTop: '2px', flexShrink: 0 }}>
                      {getCheckSummaryIcon(check.status)}
                    </span>
                    <div>
                      <h3 className="check-card-title">{check.name}</h3>
                      <div className="check-card-rule">{check.ruleRef}</div>
                    </div>
                  </div>
                  <StatusBadge status={check.status} />
                </div>

                <p className="check-card-desc">{check.explanation}</p>

                <div className="check-snippet">
                  <div className="check-snippet-label">
                    Extracted Text (Demo Placeholder)
                  </div>
                  <div className="check-snippet-code">{check.extractedText}</div>
                </div>

                <div className="check-evidence">
                  <MapPin size={13} aria-hidden="true" />
                  <span>Evidence Ref: {check.evidenceRef}</span>
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Optional Raw OCR Bounding Boxes & Confidence (shown when backend supplies ocrResults) */}
      {Array.isArray(inspection.ocrResults) && inspection.ocrResults.length > 0 && (
        <section className="card" style={{ marginTop: '20px' }}>
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">
                Raw OCR Detections &amp; Bounding Boxes
                {inspection.isMock && <DemoDataTag label="MOCK OCR" />}
              </h2>
              <span className="card-subtitle">
                Engine: {inspection.ocrEngine || 'unknown'} · Preserved verbatim with confidence scores
              </span>
            </div>
          </div>
          <div className="card-body">
            <div className="table-responsive">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Detected Text</th>
                    <th>Confidence</th>
                    <th>Bounding Box (x, y)</th>
                  </tr>
                </thead>
                <tbody>
                  {inspection.ocrResults.flatMap((res, rIdx) =>
                    (res.detected_text || []).map((item, idx) => (
                      <tr key={`${rIdx}-${idx}`}>
                        <td>{item.text}</td>
                        <td>
                          <span
                            className={`badge ${
                              item.confidence >= 0.8
                                ? 'badge-success'
                                : 'badge-warning'
                            }`}
                          >
                            {(item.confidence * 100).toFixed(1)}%
                          </span>
                        </td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: '11.5px' }}>
                          {JSON.stringify(item.bounding_box)}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
