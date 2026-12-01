# =========================
#     Base
# =========================
FROM python:3.12-slim AS base

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

# iputils-ping: blueflow.ping shells out to `ping`
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    iputils-ping \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/uv
COPY pyproject.toml uv.lock ./
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
RUN useradd -m -u 1001 blueflow && chmod +x /app/docker-entrypoint.sh

EXPOSE 8000
ENTRYPOINT ["/bin/bash", "/app/docker-entrypoint.sh"]

# =========================
#     Development
# =========================
FROM base AS develop

RUN uv sync --frozen --no-install-project --extra dev

COPY blueflow/ ./blueflow/
COPY project/ ./project/
COPY tests/ ./tests/
RUN uv sync --frozen --extra dev && chown -R blueflow:blueflow /app

USER blueflow
ENV DJANGO_SETTINGS_MODULE=project.settings.development
CMD ["python", "project/manage.py", "runserver", "0.0.0.0:8000"]

# =========================
#     Production
# =========================
FROM base AS prod

# Deps layer rebuilds on pyproject.toml/uv.lock or base-stage changes, not on source edits
RUN uv sync --frozen --no-install-project --extra prod

COPY blueflow/ ./blueflow/
COPY project/ ./project/
RUN uv sync --frozen --extra prod

ENV DJANGO_SETTINGS_MODULE=project.settings.production
# Throwaway values: production settings require them, but collectstatic never touches the DB
RUN DJANGO_SECRET_KEY=build DJANGO_ALLOWED_HOSTS=build DATABASE_URL=postgres://build/build \
    python project/manage.py collectstatic --noinput \
    && mkdir -p /app/media \
    && chown -R blueflow:blueflow /app/media

USER blueflow
CMD ["gunicorn", "project.wsgi:application", "--bind", "0.0.0.0:8000", "--access-logfile", "-", "--control-socket", "/tmp/gunicorn.ctl"]
