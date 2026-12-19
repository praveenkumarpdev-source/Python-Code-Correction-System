# Official Python image
FROM python:3.12-slim

# Python settings
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install libraries required by our questions
RUN pip install --no-cache-dir numpy sympy

# Create a non-root user
RUN useradd --create-home --uid 10001 runner

RUN mkdir -p /input && chown runner:runner /input

# Working directory
WORKDIR /workspace

# Run programs as a restricted user
USER runner

# Default Python command
CMD ["python"]