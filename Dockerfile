FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:$PATH"

RUN useradd --create-home --uid 1000 dale && mkdir /app && chown dale:dale /app
USER dale
WORKDIR /app

# Dependencias primero, para aprovechar la caché de capas
COPY --chown=dale:dale pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY --chown=dale:dale . .

EXPOSE 8000
CMD ["docker/arrancar.sh"]
