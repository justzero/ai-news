#!/bin/bash
set -e

echo "Building and starting AI News Agent..."

docker-compose down || true
docker-compose build
docker-compose up -d

echo "Agent started. Check logs with: docker-compose logs -f"
