#!/bin/bash
set -e
cd "$(dirname "$0")/.."
[ -d venv ] && source venv/bin/activate
python -m pytest tests/ -v --tb=short "$@"
