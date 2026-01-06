#!/bin/bash
# Cleanup script to remove Python cache files and temporary files

echo "🧹 Cleaning up Python cache files..."

# Remove __pycache__ directories (excluding venv)
find . -type d -name "__pycache__" -not -path "./venv/*" -exec rm -rf {} + 2>/dev/null

# Remove .pyc files (excluding venv)
find . -name "*.pyc" -not -path "./venv/*" -delete 2>/dev/null

# Remove .pyo files
find . -name "*.pyo" -not -path "./venv/*" -delete 2>/dev/null

# Remove .pytest_cache
find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null

# Remove .mypy_cache
find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null

# Remove egg-info directories
find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null

echo "✅ Cleanup complete!"

