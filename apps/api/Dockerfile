FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim
WORKDIR /project/apps/api
COPY apps/api .
RUN uv sync --frozen --no-dev
ENV PATH="/project/apps/api/.venv/bin:$PATH"
CMD alembic upgrade head && python dataset.py index && uvicorn main:app --host 0.0.0.0
