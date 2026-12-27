FROM python:3.12-slim
WORKDIR /app
ENV HOST=0.0.0.0 PORT=8000 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt && useradd --create-home desk
COPY src src
COPY scripts/run_spike.py scripts/run_spike.py
COPY fixtures/__init__.py fixtures/expected.py fixtures/
COPY fixtures/spike_5 fixtures/spike_5
COPY docs/day1_spike_report.md docs/day1_spike_report.md
COPY docs/first_pass docs/first_pass
USER desk
EXPOSE 8000
CMD ["sh","-c","export HOST=0.0.0.0 PORT=${PORT:-8000} ERRATA_ALLOW_SERVER_KEY=false && exec python -m src.web.app"]
