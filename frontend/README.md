# PackSure — Frontend (React + Vite)

Frontend application for **PackSure: AI-Based Product Label Compliance Checking System**, designed to inspect packaged product labels against the **Legal Metrology (Packaged Commodities) Rules, 2011**.

> **Note:** This frontend currently runs in **demonstration mode** (`VITE_USE_MOCK_API=true`). No OCR, OpenCV preprocessing, machine learning, or actual legal compliance verification is implemented here.

## Run Locally

```bash
cd frontend
npm install
npm run dev
```

Build for production:

```bash
npm run build
npm run preview
```

## Connecting Your Python Backend Later

1. Copy `.env.example` to `.env`:
   ```env
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   VITE_USE_MOCK_API=false
   ```
2. Implement these endpoints in your Python backend (FastAPI/Flask) to match `src/services/api.js`:
   - `POST /inspections/upload` — accepts `multipart/form-data` (`images` + metadata), returns `{ uploadId, uploadedFiles }`
   - `POST /inspections/start` — triggers OpenCV + PaddleOCR + rule verification, returns `{ inspectionId, status }`
   - `GET /inspections/{id}/results` — returns inspection summary, `images`, `extractedInfo`, and `complianceChecks`
   - `GET /inspections` — returns inspection history array (supports `?search=&status=&date=`)
   - `GET /inspections/{id}/report` — streams `application/pdf` report binary
