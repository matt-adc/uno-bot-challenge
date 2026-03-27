# Dockerfile for UNO Bot Challenge
# Uses Python 3.11+ with uv for dependency management

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install uv
RUN pip install uv

# Copy project files
COPY pyproject.toml uv.lock ./
COPY src ./src

# Install dependencies using uv
RUN uv sync --frozen --no-dev

# Expose port 8000
EXPOSE 8000

# Run the FastAPI application
# Note: Fly.io sets PORT environment variable, we use 8000 as default
CMD uv run uvicorn uno_bot_challenge.main:app --host 0.0.0.0 --port ${PORT:-8000}
