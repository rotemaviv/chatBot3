# =============================
# Pharma-Tamar Chatbot — Dockerfile
# =============================
FROM python:3.12-slim
RUN apt-get update && apt-get install -y python-is-python3

# System setup
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Install OS deps required for lxml/trafilatura & runtime utils
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential \
      libxml2 \
      libxslt1.1 \
      libxml2-dev \
      libxslt1-dev \
      curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies first (better layer caching)
COPY requirements.txt ./ 
RUN pip install --upgrade pip && pip install -r requirements.txt

# App code
COPY app ./app
COPY public ./public
COPY .env.example ./.env.example

# Create writable data dirs INSIDE the image (will be bind-mounted in compose)
RUN mkdir -p /app/data/html /app/data/pdfs /app/data/chroma

# Create a non-root user for security (ensure it exists in /etc/passwd)
RUN adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=20s \
  CMD curl -f http://localhost:8000/health || exit 1
# ...
# Default command; docker-compose can override
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

