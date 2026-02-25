#!/usr/bin/env bash
set -e

# Resolve script directory and cd there so relative paths work
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -f venv/bin/activate ]; then
  echo "Activating virtual environment..."
  source venv/bin/activate
else
  echo "Virtual environment not found. Run install_linux.sh first."
  exit 1
fi

echo "Starting CivitAIGenerationsDownloader..."
python app.py
