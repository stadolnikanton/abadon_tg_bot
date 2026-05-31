FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uv /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

COPY . .

ENV PYTHONPATH=/app

CMD ["uv", "run", "main.py"]
