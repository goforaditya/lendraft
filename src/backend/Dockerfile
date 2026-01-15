FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/backend /app/src/backend
# Also copy root files if necessary, or adjust python path. 
# Here we assume running from root context in compose, so we copy everything or structure it.
# Let's assume we build context from project root.

# For simplicity in this structure:
COPY src /app/src

# Set path
ENV PYTHONPATH=/app/src

EXPOSE 8000

CMD ["uvicorn", "backend.server:app", "--host", "0.0.0.0", "--port", "8000"]
