# Base image: slim Python for small footprint
FROM python:3.11-slim AS base

# Environment: non-buffered stdout/stderr for logs
ENV PYTHONUNBUFFERED=1 \
	PIP_NO_CACHE_DIR=1 \
	PIP_DISABLE_PIP_VERSION_CHECK=1

# Create non-root user for security
RUN adduser --disabled-password --gecos "" appuser

# Install minimal system deps (e.g., for psycopg2)
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

# Set workdir and copy dependency manifest
WORKDIR /app
COPY requirements.txt /app/requirements.txt

# Install Python dependencies
RUN pip install -r /app/requirements.txt

# Copy application code (single layer for fewer image layers)
COPY app /app/app

# Switch to non-root user
USER appuser

# Expose default port and run uvicorn
EXPOSE 8000

# Clear, explicit CMD to run the API server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
