# Serendipity backend

This directory is the final FastAPI backend. Team experiments belong in the personal directories; integrate approved backend work here.

Requires Python 3.11+ and uv.

```powershell
cd backend
uv sync
uv run fastapi dev app/main.py
```

API: http://localhost:8000
Interactive API docs: http://localhost:8000/docs
Health endpoint: http://localhost:8000/health

Optional configuration: copy `.env.example` to `.env`. `CORS_ORIGINS` is a comma-separated list of frontend origins. The development CLI loads `.env` automatically.

```powershell
uv run pytest
```

Production command:

```powershell
uv run fastapi run app/main.py --port 8000
```
