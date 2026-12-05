FROM python:3.11.10-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

COPY pyproject.toml .
RUN pip install --no-cache-dir --upgrade pip==24.2 && \
    pip install --no-cache-dir .

COPY src/ ./src/
COPY tests/ ./tests/
COPY README.md SUBMISSION.md ./

CMD ["sh", "-c", "pytest -v && python -m src.main"]