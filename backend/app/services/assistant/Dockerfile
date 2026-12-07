# Docker image for the ASSISTANT service: "Policy Help" RAG chatbot: knowledge documents, hybrid search, coverage check.
#
# Build it from the backend/ folder (the "build context"), because the image needs the shared app/core code:
#   docker build -f app/services/assistant/Dockerfile -t <dockerhub-user>/insurance-assistant-service:1.0 .
# docker-compose.yml does this for you (docker compose build).

# 1. Start from a small official image that already has Python installed
FROM python:3.14-slim

# Print logs straight away and do not write .pyc files
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

# 2. Install the Python libraries first: Docker caches this layer, so code changes do not reinstall them
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 3. Copy the application code
COPY app ./app

# 4. Switch on ONLY this service's URLs in this container (see app/main.py)
ENV SERVICES=assistant

# 5. The container listens on port 8000. Docker checks /api/health every 15 s to know it is working
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"

# 6. Command that runs when the container starts
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
