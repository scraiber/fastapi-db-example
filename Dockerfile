# syntax=docker/dockerfile:1

ARG UV_VERSION=0.12.5
ARG PYTHON_VERSION=3.14

FROM ghcr.io/astral-sh/uv:${UV_VERSION}-python${PYTHON_VERSION}-alpine AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /usr/src

# Dependencies get their own layer so app code changes don't invalidate them.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-dev --no-install-project


FROM builder AS dev-builder

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-install-project


FROM python:${PYTHON_VERSION}-alpine AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/usr/src/.venv/bin:$PATH"

RUN addgroup -S -g 1000 app && adduser -S -u 1000 -G app -H app

WORKDIR /usr/src

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=6 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health/live').status == 200 else 1)"


FROM base AS runtime

ENV PYTHONPATH=/usr/src

COPY --from=builder --chown=app:app /usr/src/.venv /usr/src/.venv
COPY --chown=app:app src/app ./app/

# The app runs out of the venv; the interpreter's own pip is dead weight and
# its vendored copies are all the vulnerability scanner ever finds here.
RUN rm -rf /usr/local/lib/python3.14/site-packages/pip* \
           /usr/local/lib/python3.14/ensurepip \
           /usr/local/bin/pip*

USER app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]


FROM base AS dev

# Keeps the repo layout so pytest's rootdir config resolves the same as on the host.
# The image runs read-only for the app user, so pytest must not try to write a cache.
ENV PYTHONPATH=/usr/src/src \
    PYTEST_ADDOPTS="-p no:cacheprovider"

COPY --from=dev-builder --chown=app:app /usr/src/.venv /usr/src/.venv
COPY --chown=app:app pyproject.toml ./
COPY --chown=app:app src ./src/

USER app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
