import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate, useParams, Link } from 'react-router-dom';
import {
  Check,
  Loader2,
  Circle,
  AlertCircle,
  ArrowRight,
  ArrowLeft,
  XCircle,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import { PROCESSING_STAGES } from '../data/dummyData';
import { getInspectionStatus, IS_MOCK_MODE } from '../services/api';

const TERMINAL_LIVE_STATUSES = new Set([
  'COMPLIANT',
  'POTENTIAL_VIOLATION',
  'PENDING_REVIEW',
  'FAILED',
]);

export default function Processing() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const state = location.state || {};

  const inspectionId = state.inspectionId || id || 'PS-DEMO-0000';
  const productName = state.productName || 'Submitted Product';

  const [currentStageIndex, setCurrentStageIndex] = useState(0);
  const [completed, setCompleted] = useState(false);
  const [failedError, setFailedError] = useState('');
  const [liveStatus, setLiveStatus] = useState(null);

  // Mock mode: visual placeholder timer only
  useEffect(() => {
    if (!IS_MOCK_MODE || completed) return undefined;

    const timer = setInterval(() => {
      setCurrentStageIndex((prev) => {
        if (prev >= PROCESSING_STAGES.length - 1) {
          clearInterval(timer);
          setCompleted(true);
          return PROCESSING_STAGES.length;
        }
        return prev + 1;
      });
    }, 850);

    return () => clearInterval(timer);
  }, [completed]);

  // Live API mode: poll GET /api/v1/inspections/:id/status
  useEffect(() => {
    if (IS_MOCK_MODE) return undefined;
    let active = true;
    let pollTimer = null;

    async function poll() {
      try {
        const res = await getInspectionStatus(inspectionId);
        if (!active) return;
        setLiveStatus(res);

        if (res.status === 'FAILED') {
          setFailedError(res.error || 'Backend processing pipeline failed.');
          setCompleted(false);
          return;
        }
        if (TERMINAL_LIVE_STATUSES.has(res.status)) {
          setCompleted(true);
          return;
        }
        pollTimer = setTimeout(poll, 1200);
      } catch (err) {
        if (!active) return;
        setFailedError(err.message || 'Unable to poll backend processing status.');
      }
    }

    poll();
    return () => {
      active = false;
      if (pollTimer) clearTimeout(pollTimer);
    };
  }, [inspectionId]);

  const progressPct = !IS_MOCK_MODE && liveStatus
    ? liveStatus.progressPct
    : completed
    ? 100
    : Math.min(95, Math.round(((currentStageIndex + 0.5) / PROCESSING_STAGES.length) * 100));

  const liveStageMap = new Map(
    (liveStatus?.stages || []).map((s) => [s.id, s])
  );

  function handleViewResults() {
    navigate(`/inspection/${encodeURIComponent(inspectionId)}/results`);
  }

  return (
    <div>
      <PageHeader
        title={IS_MOCK_MODE ? 'Inspection Pipeline Simulation' : 'Inspection Processing Status'}
        description={
          IS_MOCK_MODE
            ? 'Visual placeholder showing the 5 sequential stages your Python OCR & compliance backend will execute.'
            : 'Live status updates polled from GET /api/v1/inspections/:id/status.'
        }
        breadcrumbs={[
          { label: 'Dashboard', to: '/dashboard' },
          { label: 'New Inspection', to: '/inspection/new' },
          { label: 'Processing' },
        ]}
        showDemoTag={IS_MOCK_MODE || Boolean(liveStatus?.isMock)}
        demoTagLabel={IS_MOCK_MODE ? 'Placeholder Stage View' : 'Mock OCR Active'}
      />

      <div className="processing-wrapper">
        {(IS_MOCK_MODE || liveStatus?.isMock) && (
          <div className="info-banner" role="note">
            <AlertCircle size={17} />
            <div>
              <strong>{IS_MOCK_MODE ? 'Simulation Notice:' : 'Mock OCR Backend Active:'}</strong>{' '}
              {IS_MOCK_MODE
                ? 'No OpenCV preprocessing, PaddleOCR text extraction, or Legal Metrology rule verification is running right now.'
                : 'Backend is running with OCR_ENGINE=mock. Results are for integration testing only.'}
            </div>
          </div>
        )}

        {failedError && (
          <div className="demo-banner" role="alert" style={{ background: '#fef2f2', borderColor: '#fecaca', color: '#991b1b' }}>
            <XCircle size={17} style={{ color: '#dc2626' }} />
            <div>
              <strong>Pipeline Error:</strong> {failedError}
            </div>
          </div>
        )}

        <section className="card">
          <div className="card-header">
            <div className="card-title-group">
              <h2 className="card-title">
                {failedError
                  ? 'Processing Stopped With Error'
                  : completed
                  ? IS_MOCK_MODE
                    ? 'Simulation Complete — Ready to View Demo Results'
                    : 'Processing Complete — Ready to View Results'
                  : IS_MOCK_MODE
                  ? 'Simulating Inspection Stages…'
                  : 'Processing Inspection on Backend…'}
              </h2>
              <span className="card-subtitle">
                ID: <strong className="table-id">{inspectionId}</strong> · {productName}
              </span>
            </div>
            <span
              className={`badge ${
                failedError ? 'badge-danger' : completed ? 'badge-success' : 'badge-info'
              }`}
            >
              {failedError ? 'Failed' : completed ? 'Complete' : `${progressPct}%`}
            </span>
          </div>

          <div className="card-body">
            {state.previewUrl && (
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '14px',
                  padding: '10px 12px',
                  border: '1px solid var(--color-border)',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--color-surface-subtle)',
                  marginBottom: '16px',
                }}
              >
                <img
                  src={state.previewUrl}
                  alt="Uploaded product thumbnail"
                  style={{
                    width: '56px',
                    height: '56px',
                    objectFit: 'cover',
                    borderRadius: '6px',
                    border: '1px solid var(--color-border)',
                  }}
                />
                <div style={{ fontSize: '12.5px', color: 'var(--color-text-secondary)' }}>
                  <div style={{ fontWeight: 600, color: 'var(--color-text-primary)' }}>
                    {state.imageCount || 1} package image(s) submitted
                  </div>
                  <div>
                    {IS_MOCK_MODE
                      ? 'Image stays local until VITE_USE_MOCK_API is set to false.'
                      : 'Images uploaded securely to the FastAPI backend.'}
                  </div>
                </div>
              </div>
            )}

            <div className="processing-progress-bar" aria-label="Processing progress">
              <div
                className="processing-progress-fill"
                style={{ width: `${progressPct}%` }}
              />
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                fontSize: '12px',
                color: 'var(--color-text-muted)',
              }}
            >
              <span>
                {failedError
                  ? 'See error notice above.'
                  : completed
                  ? 'All pipeline stages finished.'
                  : `Stage ${Math.min(currentStageIndex + 1, PROCESSING_STAGES.length)} of ${
                      PROCESSING_STAGES.length
                    }`}
              </span>
              <span>{progressPct}%</span>
            </div>

            <div className="pipeline-list" role="list">
              {PROCESSING_STAGES.map((stage, idx) => {
                const liveEntry = liveStageMap.get(stage.id);
                const isFailed = !IS_MOCK_MODE && liveEntry?.state === 'failed';
                const isDone = !IS_MOCK_MODE
                  ? liveEntry?.state === 'done'
                  : completed || idx < currentStageIndex;
                const isActive = !IS_MOCK_MODE
                  ? liveEntry?.state === 'active'
                  : !completed && idx === currentStageIndex;

                return (
                  <div
                    key={stage.id}
                    role="listitem"
                    className={`pipeline-step ${isDone ? 'is-done' : ''} ${
                      isActive ? 'is-active' : ''
                    }`}
                  >
                    <div className="pipeline-step-icon" aria-hidden="true">
                      {isFailed ? (
                        <XCircle size={16} color="#dc2626" />
                      ) : isDone ? (
                        <Check size={16} />
                      ) : isActive ? (
                        <Loader2 size={16} className="spinner-icon" style={{ animation: 'spin 0.9s linear infinite' }} />
                      ) : (
                        <Circle size={12} />
                      )}
                    </div>
                    <div className="pipeline-step-body">
                      <div className="pipeline-step-title">
                        <span>
                          {idx + 1}. {stage.title}
                        </span>
                        <span className="pipeline-step-status">
                          {isFailed
                            ? 'Failed'
                            : isDone
                            ? IS_MOCK_MODE
                              ? 'Simulated'
                              : 'Done'
                            : isActive
                            ? 'Running'
                            : 'Queued'}
                        </span>
                      </div>
                      <p className="pipeline-step-desc">
                        {liveEntry?.message || stage.description}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div
            className="card-footer"
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              justifyContent: 'space-between',
              alignItems: 'center',
              gap: '12px',
            }}
          >
            <Link to="/inspection/new" className="btn btn-secondary">
              <ArrowLeft size={15} />
              <span>Back to Upload</span>
            </Link>

            <button
              type="button"
              className="btn btn-primary"
              onClick={handleViewResults}
            >
              <span>
                {IS_MOCK_MODE
                  ? completed
                    ? 'View Demo Results'
                    : 'Skip to Demo Results'
                  : 'View Results'}
              </span>
              <ArrowRight size={15} />
            </button>
          </div>
        </section>
      </div>
    </div>
  );
}
