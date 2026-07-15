FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN addgroup --system app && \
    adduser --system --ingroup app --home /home/app app

WORKDIR /app

COPY requirements-core.txt requirements-api.txt ./
RUN python -m pip install --no-cache-dir -r requirements-api.txt

COPY agent ./agent
COPY api ./api
COPY config ./config
COPY models ./models
COPY services ./services
COPY tools ./tools
COPY runtime_paths.py ./runtime_paths.py

RUN mkdir -p /app/data && chown -R app:app /app /home/app

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/', timeout=3)" || exit 1

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
