# PackSure — FastAPI Backend API Contract

This document defines the exact REST contract required to connect a separate **Python FastAPI + OpenCV + PaddleOCR + Rule Engine** backend to the existing React + Vite PackSure frontend (`frontend/src/services/api.js`) with **zero frontend redesign**.

---

## Global Configuration

- **Base URL:** `http://localhost:8000/api/v1` (configured via `VITE_API_BASE_URL` in `frontend/.env`)
- **Frontend Switch:** Set `VITE_USE_MOCK_API=false` in `frontend/.env`
- **CORS Required:** FastAPI must allow origin `http://localhost:5173` (and production domain when deployed):
  ```python
  from fastapi.middleware.cors import CORSMiddleware

  app.add_middleware(
      CORSMiddleware,
      allow_origins=["http://localhost:5173"],
      allow_credentials=True,
      allow_methods=["*"],
      allow_headers=["*"],
  )
  ```
- **Date Format Requirement:** Return `date` strictly as **`YYYY-MM-DD`** (e.g., `"2026-12-28"`). Full ISO timestamps will break the exact-match date filter in `InspectionHistory.jsx:47`.
- **Enum String Consistency:**
  - **Inspection-level `status`:** `"Compliant"` | `"Potential Violation"` | `"Pending Review"`
  - **Check-level `complianceChecks[].status`:** `"Passed"` | `"Flagged"` | `"Needs Manual Review"`

### Standard Error Response Format

The frontend (`api.js:50-53`) parses `detail` or `message` from non-2xx JSON responses:

```json
{
  "detail": "Inspection 'PS-2026-9999' not found."
}
```

> **Important FastAPI Note:** For HTTP `422` validation errors, FastAPI returns `"detail"` as a **list of objects** by default. Add a custom `RequestValidationError` handler returning a single string `detail` (or update `api.js` later to join `detail[].msg`).

---

## Core Endpoints (Already Wired in `frontend/src/services/api.js`)

### 1. Upload Packaging Images
Matches `uploadInspectionImage(files, metadata)`.

- **Method & URL:** `POST /api/v1/inspections/upload`
- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `images` (**required**, repeated `UploadFile` field — 1 to 5 files, JPG/JPEG/PNG, max 8 MB each)
  - `productName` (optional string — frontend also sends this in `/start`)
  - `category` (optional string)
  - `manufacturer` (optional string)
  - `description` (optional string)
- **Backend Security Requirement:** Verify actual file bytes (e.g., Pillow `Image.open().verify()` or OpenCV decode), enforce max size and file count server-side, and save under server-generated UUID filenames (never trust `file.filename`).
- **Response (`200` or `201` JSON):**
  ```json
  {
    "uploadId": "UP-20261230-a1b2c3",
    "uploadedFiles": ["front_label.jpg", "back_label.png"]
  }
  ```
- **Errors:**
  - `400`: Invalid file type, corrupted image, or empty upload
  - `413`: Image exceeds 8 MB limit

---

### 2. Start Inspection Pipeline
Matches `startInspection({ uploadId, metadata })`.

- **Method & URL:** `POST /api/v1/inspections/start`
- **Content-Type:** `application/json`
- **Request Body:**
  ```json
  {
    "uploadId": "UP-20261230-a1b2c3",
    "productName": "Sunrise Roasted Oats (500g)",
    "category": "Packaged Food & Beverages",
    "manufacturer": "Sunrise Foods Pvt. Ltd.",
    "description": "Stand-up zipper pouch, front and back panels."
  }
  ```
- **Response (`200` or `202` JSON):**
  ```json
  {
    "inspectionId": "PS-2026-1046",
    "status": "Processing"
  }
  ```
- **Errors:**
  - `404`: `uploadId` does not exist or expired
  - `422`: Missing required fields (`uploadId`, `productName`, `category`, `manufacturer`)

---

### 3. Get Inspection Results
Matches `getInspectionResults(inspectionId)`.

- **Method & URL:** `GET /api/v1/inspections/{inspection_id}/results`
- **Path Param:** `inspection_id` (e.g., `PS-2026-1046`)
- **Response (`200` JSON):**
  ```json
  {
    "id": "PS-2026-1046",
    "productName": "Sunrise Roasted Oats (500g)",
    "category": "Packaged Food & Beverages",
    "manufacturer": "Sunrise Foods Pvt. Ltd.",
    "description": "Stand-up zipper pouch, front and back panels.",
    "date": "2026-12-30",
    "status": "Pending Review",
    "reviewer": "Unassigned",
    "reportAvailable": true,
    "images": [
      "http://localhost:8000/static/uploads/UP-20261230-a1b2c3/front.jpg"
    ],
    "extractedInfo": {
      "productName": "Sunrise Roasted Oats (Wholegrain)",
      "manufacturer": "Sunrise Foods Pvt. Ltd., Plot 18, MIDC Pune - 411026",
      "netQuantity": "500 g",
      "mrp": "₹199.00 (incl. of all taxes)",
      "mfgDate": "11/2026 (Best before 9 months)",
      "consumerCare": "Toll Free: 1800-000-0101 | care@sunrisefoods.in",
      "otherDeclarations": "Country of Origin: India | Generic Name: Rolled Oats"
    },
    "complianceChecks": [
      {
        "id": "chk-mrp",
        "name": "MRP Declaration",
        "ruleRef": "Rule 6(1)(e)",
        "status": "Passed",
        "explanation": "MRP is stated in INR with inclusive of all taxes text.",
        "extractedText": "MRP ₹199.00 (incl. of all taxes)",
        "evidenceRef": "Region Box #4 (rear lower-left panel)"
      }
    ]
  }
  ```
- **Errors:**
  - `404`: `{ "detail": "Inspection not found." }`
  - `409` *(if async not ready)*: `{ "detail": "Inspection is still processing." }`

> **Note:** Return accessible `http(s)` image URLs (via FastAPI `StaticFiles` or signed URLs) inside `images[]`. The frontend renders them straight into `<img src={...}>`.

---

### 4. List Inspection History
Matches `getInspectionHistory(params)`.

- **Method & URL:** `GET /api/v1/inspections`
- **Optional Query Params:**
  - `search` — substring match on `id`, `productName`, `manufacturer`, or `reviewer`
  - `status` — exact match (`Compliant`, `Potential Violation`, `Pending Review`)
  - `date` — exact match `YYYY-MM-DD`
- **Response (`200` JSON):** **Flat JSON array** (do **not** wrap in `{ items: [...] }` unless you also update `api.js` and consuming pages):
  ```json
  [
    {
      "id": "PS-2026-1046",
      "productName": "Sunrise Roasted Oats (500g)",
      "category": "Packaged Food & Beverages",
      "manufacturer": "Sunrise Foods Pvt. Ltd.",
      "date": "2026-12-30",
      "status": "Compliant",
      "reviewer": "Priya Nair",
      "reportAvailable": true
    }
  ]
  ```
- **Errors:**
  - `500`: `{ "detail": "Database query failed." }`

---

### 5. Download Compliance Report (PDF)
Matches `getInspectionReport(inspectionId)`.

- **Method & URL:** `GET /api/v1/inspections/{inspection_id}/report`
- **Response (`200` Binary):**
  - `Content-Type: application/pdf`
  - `Content-Disposition: attachment; filename="PS-2026-1046-report.pdf"`
  - Body: PDF bytes (consumed via `res.blob()` in `api.js:270`)
- **Errors:**
  - `404`: `{ "detail": "Report not generated for this inspection." }`

---

## Recommended Future Endpoints (Not Yet Wired in `api.js`)

| Method & URL | Purpose | Suggested Response Shape |
|---|---|---|
| `GET /api/v1/inspections/{inspection_id}/status` | Real async stage polling for `Processing.jsx` | `{ inspectionId, status, currentStage, progressPct, stages: [{ id, state, message }], error }` |
| `GET /api/v1/dashboard/summary` | Server-computed KPIs & recent activity (replaces static `RECENT_ACTIVITY`) | `{ total, compliant, flagged, pending, recentActivity: [...] }` |
| `GET /api/v1/analytics/overview` | Replace static `MONTHLY_TRENDS`, `VIOLATION_CATEGORIES`, `CATEGORY_BREAKDOWN` | `{ monthlyTrends: [...], violationCategories: [...], categoryBreakdown: [...] }` |
| `PATCH /api/v1/inspections/{inspection_id}/review` | Allow human reviewer to override `status` / add reviewer notes | `{ id, status, reviewer, updatedAt }` |
| `GET /api/v1/health` | Simple readiness check for Settings / API info page | `{ status: "ok", ocrEngine: "PaddleOCR", version: "1.0.0" }` |
