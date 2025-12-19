#!/bin/bash
set -e

echo "Starting GitHub → Todoist sync..."

while true; do
  python3 /app/src/main.py
  echo "Sync complete at $(date)"
  sleep 300
done
