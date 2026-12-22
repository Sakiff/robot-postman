FROM python:3.12-slim AS base
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY frontend frontend
COPY migrations migrations
COPY alembic.ini .
RUN useradd --create-home robot

FROM base AS tests
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests tests
COPY pyproject.toml .
RUN chown robot /srv
USER robot
CMD ["sh", "-ec", "alembic upgrade head && python -m pytest --cov=app"]

FROM base AS runtime
USER robot
EXPOSE 8000
CMD ["sh", "-ec", "if [ -n \"$DATABASE_URL\" ]; then alembic upgrade head; fi; exec uvicorn app.main:api --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
