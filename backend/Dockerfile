FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=90 PIP_RESUME_RETRIES=20
WORKDIR /srv/backend
COPY backend/requirements.txt .
RUN pip install "torch>=2.9,<3" --index-url https://download.pytorch.org/whl/cpu
RUN pip install -r requirements.txt
RUN useradd --create-home --uid 10001 store && mkdir /storage /models && chown store:store /storage /models
COPY backend/alembic.ini ./
COPY backend/app/ app/
COPY backend/migrations/ migrations/
COPY backend/scripts/ scripts/
COPY frontend/ /srv/frontend/
USER store
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
