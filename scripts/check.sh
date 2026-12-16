#!/usr/bin/env bash
set -euo pipefail

python3 tests/test.py
python3 tests/routes.py
python3 tests/xi.py
python3 tests/finals.py
python3 tests/offseason.py
