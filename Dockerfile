# ============================================================
# 자동 트레이딩 웹 서버 (FastAPI + uvicorn)
# Base: uv 공식 이미지 (Python 3.13)
# ============================================================
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app

# ── 시스템 패키지 (빌드 도구 최소화) ─────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# ── 의존성 설치 (레이어 캐시 활용) ───────────────────────────
COPY pyproject.toml .
RUN uv pip install --system --no-cache \
    fastapi \
    "uvicorn[standard]" \
    sqlalchemy \
    pymysql \
    cryptography \
    python-dotenv \
    jinja2 \
    python-multipart \
    requests \
    slack-sdk \
    pandas \
    numpy \
    pyyaml \
    httpx

# ── 소스 복사 ─────────────────────────────────────────────────
COPY common_utils/ ./common_utils/
COPY db_utils/     ./db_utils/
COPY web/          ./web/

# ── 런타임 디렉터리 생성 ─────────────────────────────────────
RUN mkdir -p /app/logs /app/files /app/batch_scripts

# ── 포트 ─────────────────────────────────────────────────────
EXPOSE 18081

# ── 실행 ─────────────────────────────────────────────────────
CMD ["uvicorn", "web.app:app", \
     "--host", "0.0.0.0", \
     "--port", "18081", \
     "--workers", "1", \
     "--log-level", "info"]
