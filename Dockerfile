FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY commercial.py server.py engine.py metrics.py feed.py monitor.py maintenance.py parser_rpc.py parser_service.py ./
COPY public public
RUN useradd --create-home pilot && mkdir /data && chown pilot /data
ENV PILOT_MODE=pilot PILOT_AI=0 PILOT_DB=/data/pilot.sqlite3
USER pilot
EXPOSE 8080
HEALTHCHECK --interval=60s --timeout=10s --start-period=20s --retries=3 CMD ["python", "monitor.py", "private"]
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--timeout", "60", "server:application"]
