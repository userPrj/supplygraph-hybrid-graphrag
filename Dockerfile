FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LLM_MODE=replay \
    PORT=8080

COPY requirements.txt .
RUN pip install --no-cache-dir fastapi uvicorn[standard] pydantic python-dotenv httpx

COPY . .
EXPOSE 8080

CMD ["sh", "-c", "uvicorn app.api:app --host 0.0.0.0 --port ${PORT}"]
