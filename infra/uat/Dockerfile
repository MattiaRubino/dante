FROM ghcr.io/astral-sh/uv@sha256:e85be844203885286c60ffad8a858d48afb6c5a5c237ca0e67f12e74b8f174b1 AS uv
FROM python@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src PATH="/app/.venv/bin:$PATH"
COPY apps/backend/pyproject.toml apps/backend/uv.lock ./
RUN uv sync --frozen --no-default-groups --no-install-project --no-cache --no-python-downloads
COPY apps/backend/src/ src/
COPY apps/backend/migrations/ migrations/
COPY apps/backend/config/ config/
COPY infra/uat/runtime.py ./
USER 1000:1000
ENTRYPOINT ["python", "runtime.py"]
