#!/bin/bash

# Development script for Notas al Margen Backend
# This script sets up the environment and runs the FastAPI development server

echo "========================================"
echo "Setting up Notas al Margen Dev Env"
echo "========================================"

# 1. Virtual Environment Management
if [ ! -d ".venv" ]; then
    echo "[INFO] Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate

# 2. Dependency Installation (Dev includes Base)
# We use a flag file to detect changes in the dev requirements
REQ_DEV="requirements-dev.txt"
INSTALLED_FLAG=".venv/req_dev.installed"

if [ ! -f "$INSTALLED_FLAG" ]; then
    echo "[INFO] Installing development dependencies for the first time..."
    pip install --upgrade pip
    pip install -r "$REQ_DEV"
    cp "$REQ_DEV" "$INSTALLED_FLAG"
elif ! diff -q "$REQ_DEV" "$INSTALLED_FLAG" > /dev/null; then
    echo "[INFO] requirements-dev.txt changed, updating dependencies..."
    pip install -r "$REQ_DEV"
    cp "$REQ_DEV" "$INSTALLED_FLAG"
else
    echo "[SUCCESS] Dependencies are up to date."
fi

echo ""
echo "========================================"
echo "Starting FastAPI development server"
echo "Server running at: http://localhost:8000"
echo "API docs at: http://localhost:8000/docs"
echo "========================================"
echo ""

# Run FastAPI dev server pointing to the app directory
# The 'fastapi dev' command handles hot-reloading automatically
fastapi dev app/main.py