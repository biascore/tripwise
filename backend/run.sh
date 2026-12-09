#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
[ -f .env ] && export $(grep -v '^#' .env | xargs)
python -m uvicorn main:app --port 8000 --reload
