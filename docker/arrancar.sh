#!/bin/sh
# Arranque de la web: migra, recoge estáticos y lanza gunicorn.
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec gunicorn dale.wsgi:application --bind 0.0.0.0:8000 --workers 2 --timeout 30
