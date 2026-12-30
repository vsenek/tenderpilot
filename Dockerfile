FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py engine.py metrics.py ./
COPY public public
RUN useradd --create-home pilot && mkdir /data && chown pilot /data
ENV PILOT_DB=/data/pilot.sqlite3
USER pilot
EXPOSE 8080
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--timeout", "60", "server:application"]
