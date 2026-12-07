# Docker image for the USER service: register, login (issues JWT tokens), profile, password change, manage clients.
#
# Build it from the backend/ folder (the "build context"), because the image needs the shared app/core code:
#   docker build -f app/services/user/Dockerfile -t <dockerhub-user>/insurance-user-service:1.0 .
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
# The user service image also carries the demo-data scripts, so the database can be filled with:
#   docker compose exec user-service python seed.py
#   docker compose exec user-service python scripts/load_sample_docs.py
COPY seed.py ./
COPY scripts ./scripts
COPY sample_docs ./sample_docs

# 4. Switch on ONLY this service's URLs in this container (see app/main.py)
ENV SERVICES=user

# 5. The container listens on port 8000. Docker checks /api/health every 15 s to know it is working
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"

# 6. Command that runs when the container starts
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
