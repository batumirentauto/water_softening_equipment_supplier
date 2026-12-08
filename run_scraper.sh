#!/usr/bin/env bash
# Runner for Google Maps Water Softening Equipment Supplier Scraper with macOS sleep prevention.
# caffeinate flags:
# -d: Prevent display from sleeping
# -i: Prevent system from idle sleeping
# -m: Prevent disk from idle sleeping
# -s: Prevent system from sleeping when AC powered
# -u: Declare user activity

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "========================================================================"
echo " Starting Water Softening Equipment Supplier Scraper v4 (Scroll: 8 | Sleep: OFF)"
echo "========================================================================"

# Using caffeinate to ensure macOS stays awake throughout the run
exec caffeinate -dimsu ./.venv/bin/python main.py "$@"
