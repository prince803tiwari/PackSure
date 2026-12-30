# PackSure — Backend API (FastAPI)

Modular Python 3.12 backend for **PackSure – AI-Based Product Label Compliance Checking System**.

## Setup & Run (Windows PowerShell)

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI docs: `http://localhost:8000/docs`

## Run Tests

```powershell
cd backend
.venv\Scripts\pytest.exe -v
```

## OCR Engine Ownership

- **Real OCR (`app/ocr/paddle_engine.py`):** Clean `TODO` placeholder raising `OCREngineError("...not implemented...")`. Never fabricates fake output.
- **Mock OCR (`app/ocr/mock_engine.py`):** Strictly separated integration-testing engine (`is_mock=True`, `engine="mock_ocr"`). Disabled by default; enable only with `OCR_ENGINE=mock` in `backend/.env`.
