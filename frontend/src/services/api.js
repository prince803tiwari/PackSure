/**
 * PackSure Backend API Service Layer (Placeholder Integration Module)
 * ------------------------------------------------------------------
 * All communication with the independently developed Python backend
 * (OpenCV + PaddleOCR + Legal Metrology rule verification engine)
 * is intentionally isolated inside this file.
 *
 * CONFIGURATION (.env inside frontend/):
 *   VITE_API_BASE_URL=http://localhost:8000/api/v1
 *   VITE_USE_MOCK_API=true   <-- set to "false" once your Python API is live
 *
 * IMPORTANT:
 * This module does NOT perform real OCR, image processing, or legal
 * compliance verification. When VITE_USE_MOCK_API is not "false", all
 * functions return clearly labelled demonstration data.
 */

import { INSPECTIONS_DATA } from '../data/dummyData';
import { generateDemoInspectionId } from '../utils/formatters';

const RAW_ENV_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').trim();
const NORMALIZED_ENV_BASE_URL = RAW_ENV_BASE_URL.replace(/\/+$/, '');

// Only fall back to localhost during local Vite dev — never silently in production builds.
export const API_BASE_URL =
  NORMALIZED_ENV_BASE_URL || (import.meta.env.DEV ? 'http://localhost:8000/api/v1' : '');

export const IS_API_CONFIGURED = Boolean(API_BASE_URL);

export const IS_MOCK_MODE =
  String(import.meta.env.VITE_USE_MOCK_API ?? 'true').toLowerCase() !== 'false';

const DEFAULT_TIMEOUT_MS = 30000;
const UPLOAD_TIMEOUT_MS = 60000;

// In-memory store for inspections created during the current browser session (demo only).
const sessionDemoInspections = new Map();

const delay = (ms = 350) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Helper for real HTTP requests once your Python backend is connected.
 */
async function apiFetch(endpoint, options = {}, timeoutMs = DEFAULT_TIMEOUT_MS) {
  if (!API_BASE_URL) {
    throw new Error(
      'VITE_API_BASE_URL is not configured for this production build. Set it in your frontend environment variables.'
    );
  }

  const url = `${API_BASE_URL}${endpoint}`;
  const method = (options.method || 'GET').toUpperCase();
  const shouldSetJson =
    options.body !== undefined &&
    !(options.body instanceof FormData) &&
    method !== 'GET' &&
    method !== 'HEAD';

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  let response;
  try {
    response = await fetch(url, {
      ...options,
      signal: controller.signal,
      headers: {
        ...(shouldSetJson ? { 'Content-Type': 'application/json' } : {}),
        ...(options.headers || {}),
      },
    });
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw new Error('Request timed out waiting for the PackSure backend.');
    }
    throw new Error(
      `Unable to reach the PackSure API at ${API_BASE_URL}. Check network connectivity and CORS configuration.`
    );
  } finally {
    clearTimeout(timer);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const payload = await response.json();
      if (Array.isArray(payload?.detail)) {
        message = payload.detail
          .map((item) => item?.msg || JSON.stringify(item))
          .join('; ');
      } else if (payload?.detail || payload?.message) {
        message = String(payload.detail || payload.message);
      }
    } catch {
      // Fallback to default HTTP error message
    }
    throw new Error(message);
  }

  return response;
}

/**
 * 1. Upload packaged product image(s) to backend storage.
 *
 * Expected Python endpoint: POST ${API_BASE_URL}/inspections/upload
 * Payload: multipart/form-data with field name "images" (+ optional metadata)
 * Expected JSON response: { uploadId: string, uploadedFiles: string[] }
 */
export async function uploadInspectionImage(files, metadata = {}) {
  if (!IS_MOCK_MODE) {
    const formData = new FormData();
    files.forEach((file) => formData.append('images', file));
    Object.entries(metadata).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        formData.append(key, String(value));
      }
    });
    const res = await apiFetch(
      '/inspections/upload',
      {
        method: 'POST',
        body: formData,
      },
      UPLOAD_TIMEOUT_MS
    );
    return res.json();
  }

  await delay(300);
  return {
    uploadId: `UP-DEMO-${Date.now()}`,
    uploadedFiles: files.map((file) => file.name),
    isDemo: true,
  };
}

/**
 * 2. Trigger the Python OpenCV + PaddleOCR + Rule Engine pipeline.
 *
 * Expected Python endpoint: POST ${API_BASE_URL}/inspections/start
 * Payload JSON: { uploadId, productName, category, manufacturer, description }
 * Expected JSON response: { inspectionId: string, status: string }
 */
export async function startInspection({ uploadId, metadata, previewUrls = [] }) {
  if (!IS_MOCK_MODE) {
    const res = await apiFetch('/inspections/start', {
      method: 'POST',
      body: JSON.stringify({
        uploadId,
        productName: metadata.productName,
        category: metadata.category,
        manufacturer: metadata.manufacturer,
        description: metadata.description || '',
      }),
    });
    return res.json();
  }

  await delay(400);
  const id = generateDemoInspectionId();
  const todayIso = new Date().toISOString().slice(0, 10);

  // Build clearly labelled demonstration result referencing the user's actual uploaded image previews.
  const demoRecord = {
    id,
    productName: metadata.productName.trim(),
    category: metadata.category,
    manufacturer: metadata.manufacturer.trim(),
    description: metadata.description?.trim() || 'Uploaded via New Inspection workflow (demo).',
    date: todayIso,
    status: 'Pending Review',
    reviewer: 'Unassigned (Demo Mode)',
    reportAvailable: true,
    isDemo: true,
    images: previewUrls,
    extractedInfo: {
      productName: `${metadata.productName.trim()} (placeholder echo)`,
      manufacturer: `${metadata.manufacturer.trim()} — street/PIN extraction pending OCR`,
      netQuantity: '[Awaiting PaddleOCR extraction]',
      mrp: '[Awaiting PaddleOCR extraction]',
      mfgDate: '[Awaiting PaddleOCR extraction]',
      consumerCare: '[Awaiting PaddleOCR extraction]',
      otherDeclarations: '[Awaiting Python rule verification engine]',
    },
    complianceChecks: [
      {
        id: 'chk-mrp',
        name: 'MRP Declaration',
        ruleRef: 'Rule 6(1)(e) — Placeholder Ref',
        status: 'Needs Manual Review',
        explanation:
          'Demonstration placeholder only. Connect your Python OpenCV + PaddleOCR backend to extract and check MRP formatting.',
        extractedText: '[No OCR executed in frontend mock mode]',
        evidenceRef: 'Awaiting bounding box coordinates from Python API',
      },
      {
        id: 'chk-netqty',
        name: 'Net Quantity Declaration',
        ruleRef: 'Rule 6(1)(c) — Placeholder Ref',
        status: 'Needs Manual Review',
        explanation:
          'Demonstration placeholder only. Actual SI unit validation will run in your Python backend.',
        extractedText: '[No OCR executed in frontend mock mode]',
        evidenceRef: 'Awaiting bounding box coordinates from Python API',
      },
      {
        id: 'chk-mfg',
        name: 'Manufacturer / Packer Details',
        ruleRef: 'Rule 6(1)(a) — Placeholder Ref',
        status: 'Passed',
        explanation:
          'Form input was supplied by the inspector. Label-text cross-verification requires backend OCR.',
        extractedText: metadata.manufacturer.trim(),
        evidenceRef: 'Submitted metadata (not extracted from image)',
      },
      {
        id: 'chk-care',
        name: 'Consumer Care Information',
        ruleRef: 'Rule 6(2) — Placeholder Ref',
        status: 'Flagged',
        explanation:
          'Example flagged card shown to illustrate how missing contact fields will appear once backend verification runs.',
        extractedText: '[Placeholder — simulated missing field]',
        evidenceRef: 'Demo UI illustration only',
      },
      {
        id: 'chk-other',
        name: 'Other Mandatory Declarations',
        ruleRef: 'Rule 6(1)(b)/(d) — Placeholder Ref',
        status: 'Needs Manual Review',
        explanation:
          'Generic name, manufacturing date, and country of origin checks await Python rule engine output.',
        extractedText: '[No OCR executed in frontend mock mode]',
        evidenceRef: 'Awaiting backend evidence crop',
      },
      {
        id: 'chk-font',
        name: 'Font Size Review',
        ruleRef: 'Rule 7 (Table I) — Placeholder Ref',
        status: 'Needs Manual Review',
        explanation:
          'Numeral height review requires calibrated OpenCV measurement on the Principal Display Panel.',
        extractedText: '[Calibration required in OpenCV pipeline]',
        evidenceRef: 'Awaiting PDP region metadata',
      },
    ],
  };

  sessionDemoInspections.set(id, demoRecord);

  return {
    inspectionId: id,
    status: 'Processing (Demo)',
    isDemo: true,
    record: demoRecord,
  };
}

/**
 * 3. Poll real backend processing status for an inspection.
 *
 * Expected Python endpoint: GET ${API_BASE_URL}/inspections/{id}/status
 */
export async function getInspectionStatus(inspectionId) {
  if (!IS_MOCK_MODE) {
    const res = await apiFetch(`/inspections/${encodeURIComponent(inspectionId)}/status`);
    return res.json();
  }

  await delay(150);
  return {
    inspectionId,
    status: 'COMPLETED',
    currentStage: 'report',
    progressPct: 100,
    isMock: true,
    error: null,
    stages: [],
  };
}

/**
 * 4. Fetch inspection results for a given inspection ID.
 *
 * Expected Python endpoint: GET ${API_BASE_URL}/inspections/{id}/results
 * Expected JSON response: { id, productName, status, images, extractedInfo, complianceChecks, ... }
 */
export async function getInspectionResults(inspectionId) {
  if (!IS_MOCK_MODE) {
    const res = await apiFetch(`/inspections/${encodeURIComponent(inspectionId)}/results`);
    return res.json();
  }

  await delay(250);
  if (sessionDemoInspections.has(inspectionId)) {
    return sessionDemoInspections.get(inspectionId);
  }
  const found = INSPECTIONS_DATA.find((item) => item.id === inspectionId);
  if (!found) {
    throw new Error(`Inspection "${inspectionId}" was not found in demonstration records.`);
  }
  return found;
}

/**
 * 4. Fetch inspection history list (with optional client/server filter params).
 *
 * Expected Python endpoint: GET ${API_BASE_URL}/inspections?search=&status=&date=
 * Expected JSON response: Array<InspectionSummary>
 */
export async function getInspectionHistory(params = {}) {
  if (!IS_MOCK_MODE) {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.status && params.status !== 'All') query.set('status', params.status);
    if (params.date) query.set('date', params.date);
    const qs = query.toString();
    const res = await apiFetch(`/inspections${qs ? `?${qs}` : ''}`);
    return res.json();
  }

  await delay(180);
  const combined = [...Array.from(sessionDemoInspections.values()), ...INSPECTIONS_DATA];
  return combined;
}

/**
 * 5. Fetch downloadable inspection report (Blob PDF from Python backend).
 *
 * Expected Python endpoint: GET ${API_BASE_URL}/inspections/{id}/report
 * Expected response: application/pdf binary stream
 */
export async function getInspectionReport(inspectionId) {
  if (!IS_MOCK_MODE) {
    const res = await apiFetch(
      `/inspections/${encodeURIComponent(inspectionId)}/report`,
      {},
      UPLOAD_TIMEOUT_MS
    );
    return res.blob();
  }

  await delay(300);
  return {
    isDemo: true,
    inspectionId,
    message:
      'Mock mode active: downloading a clearly marked demonstration summary file instead of a backend-generated PDF.',
  };
}
