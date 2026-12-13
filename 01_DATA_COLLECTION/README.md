# 01_DATA_COLLECTION

## Purpose
Browser-based mouse event collector with a FastAPI backend, WebSocket streaming, and HTML/CSS/JavaScript frontend.

## Contents
- .env.example
- CHANGES.md
- DEPLOY.md
- docker-compose.yml
- Dockerfile
- Folder: backend/
- Folder: frontend/

## Review notes
The collector writes session data under an opaque server-generated folder name and validates message size, task/event names, numeric values, coordinates, timestamp order, and per-session event totals. Admin routes are disabled until a deployment secret is supplied through `ADMIN_TOKEN`; they require `X-Admin-Token`. Deploy only behind HTTPS and a rate-limiting reverse proxy. Runtime route checks used temporary data paths; browser-driven collection and real deployment security have not been exercised. See `DEPLOY.md` for configuration.
