FROM python:3.12-slim-bookworm
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && pip check
COPY app app
RUN useradd --create-home worker && mkdir /data && chown worker /data
USER worker
ENV DATA_DIR=/data OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
CMD ["python","-m","uvicorn","app.main:create_app","--factory","--host","0.0.0.0","--port","8000"]
