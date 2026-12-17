FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/ai_engine/src \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000

WORKDIR /app

RUN groupadd --gid 10001 appgroup \
    && useradd --uid 10001 --gid appgroup --create-home appuser

COPY backend/pyproject.toml backend/pyproject.toml
COPY backend/app backend/app
COPY backend/alembic backend/alembic
COPY backend/alembic.ini backend/alembic.ini
COPY backend/mcp_server.py backend/mcp_server.py
COPY ai_engine/pyproject.toml ai_engine/pyproject.toml
COPY ai_engine/src ai_engine/src

WORKDIR /app/backend

RUN python -m pip install --upgrade pip \
    && python -m pip install -e '/app/backend[phase6,phase7]' \
    && python -m pip install -e '/app/ai_engine[phase6]'

COPY backend/docker-entrypoint.sh /usr/local/bin/intellidesk-entrypoint
RUN chmod 0755 /usr/local/bin/intellidesk-entrypoint \
    && mkdir -p /app/backend/data /app/backend/data/chroma \
    && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=3)" || exit 1

ENTRYPOINT ["intellidesk-entrypoint"]
