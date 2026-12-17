#!/usr/bin/env bash
# Start step: bring the database up to date, seed review data, then serve.
set -e
python manage.py migrate --noinput
python manage.py seed
exec gunicorn ajaia.wsgi:application --bind 0.0.0.0:"${PORT:-8000}" --workers 2 --timeout 60
