#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$DIR/.venv"
export PORT="${PORT:-8080}"

# Kill any process occupying the port
python3 "$DIR/kill_port.py" || true

# Set up venv if needed
if [ ! -f "$VENV/bin/python" ]; then
  echo "Creating virtual environment..."
  uv venv "$VENV"
fi

# Install/sync deps
echo "Installing dependencies..."
uv pip install --python "$VENV/bin/python" -r "$DIR/requirements.txt" -q

# Run
cd "$DIR"
exec "$VENV/bin/python" -m uvicorn main:app --host 0.0.0.0 --port "$PORT"
