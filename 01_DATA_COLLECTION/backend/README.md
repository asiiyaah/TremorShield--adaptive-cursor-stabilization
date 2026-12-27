# 01_DATA_COLLECTION/backend

## Purpose
FastAPI endpoints, WebSocket session handling, CSV persistence, downloads, and optional delivery logic.

## Contents
- main.py
- requirements.txt

## Review notes
The inventory above reflects the current folder contents. Existing code and data were not changed during this documentation review.

## Local development

Use the repository-root `.venv` and the shared collector dependency group (`requirements/collector.txt`). The Docker image continues to install from this directory's `requirements.txt`, which is kept for image build isolation.

From the repository root, run the service with:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir 01_DATA_COLLECTION/backend --reload
```
