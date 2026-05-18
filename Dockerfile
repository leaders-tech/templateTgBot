# This file builds the production Telegram bot image.
# Edit this file when runtime packages, ports, or container startup rules change.
# Copy a stage pattern here only when adding another deployable Python service.
FROM python:3.14-slim-trixie AS builder

COPY --from=ghcr.io/astral-sh/uv:0.11.0 /uv /uvx /bin/

ENV UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY tgbot ./tgbot
COPY main.py ./main.py

FROM python:3.14-slim-trixie AS runtime

ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN groupadd --gid 10001 app && \
    useradd --uid 10001 --gid 10001 --create-home --shell /usr/sbin/nologin app && \
    mkdir -p /data && \
    chown -R app:app /app /data

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app/tgbot /app/tgbot
COPY --from=builder /app/main.py /app/main.py

USER app

EXPOSE 8080

CMD ["python", "-m", "tgbot.web"]
