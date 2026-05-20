FROM python:3.11-slim

LABEL maintainer="AgentFlow Contributors"
LABEL description="AgentFlow — Modular multi-agent collaboration platform"

# Prevent Python from writing .pyc files and enable unbuffered output
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends git && \
    rm -rf /var/lib/apt/lists/*

# Copy dependency files first for better layer caching
COPY pyproject.toml README.md LICENSE ./
COPY agentflow/ agentflow/

# Install the package
RUN pip install --no-cache-dir .

# Copy the rest of the project
COPY agents/ agents/
COPY skills/ skills/
COPY workflows/ workflows/
COPY web/ web/
COPY cli/ cli/

# Create runtime directories
RUN mkdir -p workspace packages/cache

# Expose the web server port
EXPOSE 8765

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8765/api/agents')" || exit 1

# Run the web server
CMD ["agentflow", "run", "--host", "0.0.0.0", "--port", "8765"]
