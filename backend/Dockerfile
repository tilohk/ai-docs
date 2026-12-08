# Build context: repository root (docker build -f backend/Dockerfile .)

# Stage 1: build the React frontend into static files
FROM node:24-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Python runtime that serves the API and the static frontend
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN useradd --system --uid 1001 --no-create-home appuser \
    && chown -R appuser:appuser /app

COPY --chown=appuser:appuser backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY --chown=appuser:appuser backend/src ./src
COPY --chown=appuser:appuser backend/README.md ./
COPY --chown=appuser:appuser --from=frontend /frontend/dist ./src/backend/static

RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"

USER appuser

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
