FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py index.html ./
# Files can arrive readable only by their owner, so open them for the restricted user below.
RUN chmod 644 app.py index.html
ENV HOME=/tmp
USER nobody
# One process, so the counters in app.py see every request.
CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 130 app:app
