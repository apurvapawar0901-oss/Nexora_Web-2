#!/usr/bin/env bash
# NEXORA WEB — run on macOS / Linux:  bash run.sh
cd "$(dirname "$0")"
if [ ! -d venv ]; then
  echo "First run: setting things up..."
  python3 -m venv venv && ./venv/bin/pip install --quiet -r requirements.txt
fi
echo "Open http://127.0.0.1:5000   |   Admin: http://127.0.0.1:5000/admin   (Ctrl+C to stop)"
./venv/bin/python app.py
