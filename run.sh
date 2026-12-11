#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
archive="${1:?Usage: bash run.sh /path/to/GAN_NIDS_Member_A.zip [auto|cpu|mps|cuda]}"
device="${2:-auto}"
if [ ! -x .venv/bin/python ]; then
  uv venv --python 3.12 .venv
fi
UV_HTTP_TIMEOUT=60 UV_LINK_MODE=copy uv pip install --python .venv/bin/python --index-url "${MEMBER_B_PYPI_INDEX:-https://pypi.tuna.tsinghua.edu.cn/simple}" -r requirements.lock
mkdir -p local/logs
.venv/bin/python -u src/prepare.py --archive "$archive" 2>&1 | tee local/logs/prepare.log
.venv/bin/python -u src/critical_checks.py 2>&1 | tee local/logs/critical_checks.log
.venv/bin/python -m unittest discover -s src -p 'test_*.py' -v
.venv/bin/python -u src/generate.py --mode smoke --device "$device" 2>&1 | tee local/logs/smoke_v2.log
.venv/bin/python -u src/generate.py --mode full --device "$device" 2>&1 | tee local/logs/full.log
.venv/bin/python -u src/evaluate.py 2>&1 | tee local/logs/evaluate_v2_complete.log
.venv/bin/python -u src/report.py
.venv/bin/python -u src/verify.py --require-full-quotas
