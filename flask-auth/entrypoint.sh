#!/bin/sh
set -e

echo "Waiting for database..."

# Initialize migrations if not already done
if [ ! -f "migrations/env.py" ]; then
    echo "Initializing migrations..."
    flask db init
    flask db migrate -m "initial migration"
fi

echo "Running database migrations..."
flask db upgrade

echo "Starting gunicorn..."
exec gunicorn --bind 0.0.0.0:8000 --workers 4 --worker-class sync --timeout 120 wsgi:app
