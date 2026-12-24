#!/bin/bash
cd "$(dirname "$0")"
python3 run.py "${1:-8765}"
