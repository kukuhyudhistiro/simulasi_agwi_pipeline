# Optional FastAPI backend (the Vercel app does not need it: it runs Python in Pyodide).
# Build from the repository root so python/ and the samples are in the context:
#   docker build -f backend/Dockerfile -t agwi-api .
#   docker run -p 8000:8000 -e CORS_ORIGINS=http://localhost:5173 agwi-api
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    AGWI_SAMPLES=/app/samples PORT=8000

WORKDIR /app
COPY python/ /app/python/
COPY backend/ /app/backend/
COPY frontend/public/samples/ /app/samples/
RUN pip install --no-cache-dir /app/python -r /app/backend/requirements.txt

WORKDIR /app/backend
EXPOSE 8000
# Render, Railway and Fly.io set $PORT; default 8000.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
