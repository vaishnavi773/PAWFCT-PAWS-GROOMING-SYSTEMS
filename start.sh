#!/bin/sh
# Start script for hosting (Gregale and similar). Not used on your own PC.
# --preload loads Django once before the workers start, so all of them share
# the same settings (including a generated secret key when none is set).
#   sh start.sh release  -> runs before a new version goes live (PostgreSQL only)
#   sh start.sh          -> starts the website
set -e

make_admin() {
    # Creates the admin login once, from DJANGO_SUPERUSER_EMAIL / _NAME / _PASSWORD.
    if [ -n "$DJANGO_SUPERUSER_EMAIL" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
        python manage.py createsuperuser --noinput 2>/dev/null || echo "admin user already exists"
    fi
}

if [ "$1" = "release" ]; then
    if [ -n "$DATABASE_URL$MIGRATION_DATABASE_URL" ]; then
        python manage.py migrate --noinput
        make_admin
    fi
    exit 0
fi

# No PostgreSQL: set up the temporary SQLite database at every start.
if [ -z "$DATABASE_URL" ]; then
    python manage.py migrate --noinput
    make_admin
fi

exec gunicorn pawfect_paws_grooming_system.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" --workers 2 --preload --access-logfile -
