FROM python:3.14-slim
WORKDIR /app
ENV HOST=0.0.0.0 PORT=8000 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt && useradd --create-home desk
COPY src src
COPY scripts/run_spike.py scripts/run_spike.py
COPY fixtures fixtures
COPY docs/day1_spike_report.md docs/day1_spike_report.md
COPY docs/first_pass docs/first_pass
USER desk
EXPOSE 8000
CMD ["python","-m","src.web.app"]
