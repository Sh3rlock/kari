web: python manage.py migrate && python manage.py collectstatic --noinput && gunicorn kari.wsgi --bind 0.0.0.0:$PORT
