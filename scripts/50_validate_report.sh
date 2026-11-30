#!/usr/bin/env bash
cd "$(dirname "$0")/.."; source .venv/bin/activate 2>/dev/null
bash scripts/01_ssh_open.sh >/dev/null || true
python agent/validate.py && python agent/report.py
