#!/bin/bash
set -e

# AWS Cost Explorer Dashboard Startup Script

echo "Starting AWS Cost Explorer Dashboard..."

# Wait for dependencies (Redis) to be ready
echo "Checking dependencies..."

if [ -n "$REDIS_URL" ]; then
    echo "Waiting for Redis to be ready..."
    timeout=30
    while [ $timeout -gt 0 ]; do
        if nc -z redis 6379 2>/dev/null; then
            echo "Redis is ready!"
            break
        fi
        echo "Waiting for Redis... ($timeout seconds remaining)"
        sleep 2
        timeout=$((timeout - 2))
    done
    
    if [ $timeout -le 0 ]; then
        echo "Warning: Redis not available, continuing without cache"
    fi
fi

# Validate AWS credentials/configuration
echo "Validating AWS configuration..."
if [ -z "$AWS_DEFAULT_REGION" ]; then
    export AWS_DEFAULT_REGION=us-east-1
    echo "Set default AWS region to us-east-1"
fi

# Check if configuration files exist
if [ ! -f "/app/config/aws_accounts.yaml" ]; then
    echo "Warning: AWS accounts configuration not found!"
    echo "Please mount config/aws_accounts.yaml or provide it in the image"
fi

# Set up logging directory
mkdir -p /app/logs
echo "Log directory ready"

# Run database migrations or setup tasks if needed
# (Add any initialization tasks here)

# Choose the appropriate server based on environment
if [ "$FLASK_ENV" = "development" ]; then
    echo "Starting in development mode..."
    exec python src/dashboard_app.py
else
    echo "Starting in production mode with Gunicorn..."
    
    # Production settings
    WORKERS=${WORKERS:-4}
    WORKER_CLASS=${WORKER_CLASS:-gevent}
    WORKER_CONNECTIONS=${WORKER_CONNECTIONS:-1000}
    MAX_REQUESTS=${MAX_REQUESTS:-1000}
    MAX_REQUESTS_JITTER=${MAX_REQUESTS_JITTER:-100}
    TIMEOUT=${TIMEOUT:-120}
    KEEPALIVE=${KEEPALIVE:-5}
    
    echo "Gunicorn configuration:"
    echo "  Workers: $WORKERS"
    echo "  Worker class: $WORKER_CLASS" 
    echo "  Worker connections: $WORKER_CONNECTIONS"
    echo "  Timeout: $TIMEOUT seconds"
    
    exec gunicorn \
        --bind ${DASHBOARD_HOST:-0.0.0.0}:${DASHBOARD_PORT:-8080} \
        --workers $WORKERS \
        --worker-class $WORKER_CLASS \
        --worker-connections $WORKER_CONNECTIONS \
        --max-requests $MAX_REQUESTS \
        --max-requests-jitter $MAX_REQUESTS_JITTER \
        --timeout $TIMEOUT \
        --keepalive $KEEPALIVE \
        --preload \
        --access-logfile - \
        --error-logfile - \
        --log-level ${LOG_LEVEL:-info} \
        src.dashboard_app:server
fi