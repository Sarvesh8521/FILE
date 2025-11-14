#!/bin/bash

# Product Import System - Development Startup Script

echo "Starting Product Import System in Development Mode..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Docker is not running. Please start Docker first."
    exit 1
fi

# Start infrastructure services
echo "Starting PostgreSQL, Redis, and MinIO..."
cd backend
docker-compose up -d

# Wait for services to be ready
echo "Waiting for services to be ready..."
sleep 10

# Check if services are healthy
echo "Checking service health..."
docker-compose ps

# Setup MinIO bucket (if not already exists)
echo "Setting up S3 bucket..."
docker run --rm --network=host -e MC_HOST_minio=http://minioadmin:minioadmin@localhost:9000 minio/mc mb minio/product-imports || true

# Set environment variables
export DATABASE_URL="postgresql://user:password@localhost:5432/product_import"
export REDIS_URL="redis://localhost:6379/0"
export AWS_ACCESS_KEY_ID="minioadmin"
export AWS_SECRET_ACCESS_KEY="minioadmin"
export AWS_S3_BUCKET="product-imports"
export AWS_ENDPOINT_URL="http://localhost:9000"
export SECRET_KEY="dev-secret-key"
export ALLOWED_ORIGINS="http://localhost:3000"

# Create database tables
echo "Creating database tables..."
python -c "
from app.database import engine
from app.models.product_models import Base as ProductBase
from app.models.upload_models import Base as UploadBase

ProductBase.metadata.create_all(bind=engine)
UploadBase.metadata.create_all(bind=engine)
print('Database tables created successfully')
"

echo ""
echo "=== Development Environment Ready ==="
echo "FastAPI Backend: http://localhost:8000"
echo "API Documentation: http://localhost:8000/docs"
echo "Frontend: http://localhost:3000"
echo "MinIO Console: http://localhost:9001 (minioadmin/minioadmin)"
echo ""
echo "To start the backend:"
echo "  cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "To start the worker:"
echo "  cd backend && celery -A app.workers.tasks worker --loglevel=info"
echo ""
echo "To start the frontend:"
echo "  cd frontend && python -m http.server 3000"
echo ""
