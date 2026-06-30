#!/bin/bash
set -e

echo "GlowBook API — starting up..."

# Wait for database
echo "Waiting for database..."
until python -c "
import asyncio, asyncpg, os
async def check():
    conn = await asyncpg.connect(
        host=os.getenv('POSTGRES_HOST','db'),
        port=int(os.getenv('POSTGRES_PORT','5432')),
        user=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD'),
        database=os.getenv('POSTGRES_DB'),
    )
    await conn.close()
asyncio.run(check())
" 2>/dev/null; do
  echo "  database not ready, retrying in 2s..."
  sleep 2
done
echo "Database ready."

# Wait for Redis — use redis-cli with password if set
echo "Waiting for Redis..."
REDIS_HOST=${REDIS_HOST:-redis}
REDIS_PORT=${REDIS_PORT:-6379}
REDIS_PASSWORD=${REDIS_PASSWORD:-}

until redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ${REDIS_PASSWORD:+-a "$REDIS_PASSWORD"} --no-auth-warning ping 2>/dev/null | grep -q PONG; do
  echo "  redis not ready, retrying in 2s..."
  sleep 2
done
echo "Redis ready."

# Run Alembic migrations
echo "Running database migrations..."
alembic upgrade head
echo "Migrations complete."

# Start Gunicorn with Uvicorn workers
echo "Starting Gunicorn..."
exec gunicorn app.main:app \
    --worker-class uvicorn.workers.UvicornWorker \
    --workers ${GUNICORN_WORKERS:-4} \
    --bind 0.0.0.0:8000 \
    --timeout 120 \
    --keep-alive 5 \
    --max-requests 1000 \
    --max-requests-jitter 100 \
    --access-logfile - \
    --error-logfile - \
    --log-level ${LOG_LEVEL:-info}
