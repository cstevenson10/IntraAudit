release: python manage.py migrate --noinput && python manage.py collectstatic --noinput
web: gunicorn intraAudit.wsgi:application --log-file -
