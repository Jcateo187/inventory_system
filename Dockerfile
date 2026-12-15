# syntax=docker/dockerfile:1.7
# ReflexStock Production Multi-Stage Dockerfile
# Targets:
#   - backend  : Reflex production backend-only ASGI server (for docker-compose.yml)
#   - frontend : Static React/Vite SPA served via Nginx reverse proxy (for docker-compose.yml)
#   - render   : Default single-container production image (Nginx + Reflex prod backend on $PORT)
#                for Render, Railway, Hugging Face Spaces, or standalone `docker build .`

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    REFLEX_TELEMETRY_ENABLED=false \
    REFLEX_ENV=prod

WORKDIR /app

# Install runtime dependencies needed by Reflex export, curl healthchecks, and unzip
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt ./
RUN grep -v -i "^pygame" requirements.txt > requirements.docker.txt \
    && pip install --upgrade pip \
    && pip install -r requirements.docker.txt

COPY rxconfig.py alembic.ini ./
COPY alembic ./alembic
COPY inventory_system ./inventory_system

# ---------------------------------------------------------------------------
# Stage 1: Production Backend (`docker compose` target: backend)
# ---------------------------------------------------------------------------
FROM base AS backend

RUN mkdir -p /app/data
ENV INVENTORY_DB_PATH=/app/data/reflex.db \
    GRANIAN_WORKERS=1 \
    LOG_LEVEL=INFO

EXPOSE 8000

HEALTHCHECK --interval=20s --timeout=5s --start-period=25s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/health || exit 1

CMD ["reflex", "run", "--env", "prod", "--backend-only", "--backend-host", "0.0.0.0", "--backend-port", "8000"]

# ---------------------------------------------------------------------------
# Stage 2: Build Static Frontend SPA (`reflex export --frontend-only`)
# Uses API_URL=http://localhost so Reflex's SAME_DOMAIN_HOSTNAMES resolver
# automatically upgrades to https:///wss:// on ANY Render/HTTPS domain!
# ---------------------------------------------------------------------------
FROM base AS frontend-builder

ARG API_URL=http://localhost
ENV API_URL=${API_URL} \
    REFLEX_USE_NPM=0

RUN reflex init \
    && reflex export --frontend-only --no-zip

# ---------------------------------------------------------------------------
# Stage 3: Production Nginx Frontend (`docker compose` target: frontend)
# ---------------------------------------------------------------------------
FROM nginx:1.27-alpine AS frontend

RUN rm -f /etc/nginx/conf.d/default.conf
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=frontend-builder /app/.web/build/client /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=20s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1

# ---------------------------------------------------------------------------
# Stage 4 (Default Final Stage): Single-Container Render Production Image
# Runs Nginx on $PORT (default 10000) + Reflex prod backend on 127.0.0.1:8000
# ---------------------------------------------------------------------------
FROM backend AS render

RUN apt-get update && apt-get install -y --no-install-recommends \
    nginx \
    gettext-base \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/nginx/sites-enabled/default /etc/nginx/conf.d/default.conf \
    && mkdir -p /etc/nginx/templates /usr/share/nginx/html

COPY --from=frontend-builder /app/.web/build/client /usr/share/nginx/html
COPY deploy/nginx.render.conf.template /etc/nginx/templates/default.conf.template
COPY deploy/start_render.sh /app/start_render.sh

# Normalize CRLF -> LF (Windows-safe) and mark executable
RUN sed -i 's/\r$//' /app/start_render.sh && chmod +x /app/start_render.sh

ENV PORT=10000 \
    GRANIAN_WORKERS=1 \
    INVENTORY_DB_PATH=/app/data/reflex.db \
    ADMIN_SIGNUP_PIN=12345 \
    LOG_LEVEL=INFO

EXPOSE 10000

HEALTHCHECK --interval=30s --timeout=10s --start-period=35s --retries=3 \
    CMD curl -fsS http://127.0.0.1:${PORT}/api/health || exit 1

CMD ["/app/start_render.sh"]
