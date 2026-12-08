FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/incidentiq/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir 'psycopg[binary]==3.2.6' && useradd --create-home --uid 10001 incidentiq
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini .
COPY frontend/public /opt/incidentiq/frontend/public
ENV FRONTEND_DIR=/opt/incidentiq/frontend/public AUTO_CREATE_SCHEMA=0
USER incidentiq
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
