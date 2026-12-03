# Multi-stage production container for RooflineOS Studio (React SPA + FastAPI + roofline-router)
FROM node:22-slim AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN --mount=type=secret,id=build_ca,target=/tmp/roofline-build-ca.pem,required=false \
    if [ -f /tmp/roofline-build-ca.pem ]; then \
      npm_config_cafile=/tmp/roofline-build-ca.pem npm ci || npm_config_cafile=/tmp/roofline-build-ca.pem npm install; \
    else \
      npm ci || npm install; \
    fi
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS runtime
WORKDIR /app/platform
ENV PYTHONUNBUFFERED=1

COPY router/ ./router/
COPY backend/ ./backend/
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN --mount=type=secret,id=build_ca,target=/tmp/roofline-build-ca.pem,required=false \
    if [ -f /tmp/roofline-build-ca.pem ]; then \
      PIP_CERT=/tmp/roofline-build-ca.pem pip install --no-cache-dir -e ./router -e ./backend; \
    else \
      pip install --no-cache-dir -e ./router -e ./backend; \
    fi

WORKDIR /app/platform/backend
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
