# Runs FeedbackLoop on a web host. See docs/HOSTING.md
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN install -m 755 scripts/feedbackloop /usr/local/bin/feedbackloop

# /data must be a disk the host keeps. The app won't start without it,
# so reviews can't be saved somewhere that disappears on the next restart.
ENV DATABASE_PATH=/data/database.db PYTHONUNBUFFERED=1

CMD ["sh", "-c", "exec gunicorn --workers 2 --bind 0.0.0.0:${PORT:-8000} --access-logfile - wsgi_app:application"]
