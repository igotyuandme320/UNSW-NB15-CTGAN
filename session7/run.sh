#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
archive="${1:?Usage: bash session7/run.sh /path/to/GAN_NIDS_Member_A.zip}"
export SESSION7_A_ARCHIVE="$archive"
mkdir -p session7/local
if [ ! -x .venv/bin/python ]; then
  uv venv --python 3.12 .venv
fi
uv pip install --python .venv/bin/python -r requirements.lock
if [ ! -f local/full/ctgan_model.pkl ] || [ ! -f local/full/ctgan_random_forest.joblib ] || [ ! -f local/full/ctgan_synthetic.csv ] || [ ! -f local/full/predictions.csv ]; then
  bash run.sh "$archive"
fi
.venv/bin/python src/prepare.py --archive "$archive"
.venv/bin/python session7/src/register_run.py
.venv/bin/python -m unittest discover -s session7/src -p 'test_*.py' -v
.venv/bin/python -u session7/src/train_log.py 2>&1 | tee session7/local/log_training.log
.venv/bin/python -u session7/src/pools.py raw 2>&1 | tee session7/local/raw_pool.log
.venv/bin/python -u session7/src/pools.py log 2>&1 | tee session7/local/log_pool.log
.venv/bin/python -u session7/src/evaluate.py fit 2>&1 | tee session7/local/rf_fit.log
.venv/bin/python -u session7/src/evaluate.py quality 2>&1 | tee session7/local/quality.log
.venv/bin/python -u session7/src/evaluate.py evaluate 2>&1 | tee session7/local/final_evaluation.log
.venv/bin/python session7/src/report_tables.py
if [ ! -x .venv-pdf/bin/python ]; then
  uv venv --python 3.12 .venv-pdf
  uv pip install --python .venv-pdf/bin/python -r requirements-pdf.lock
fi
MPLCONFIGDIR=session7/tmp/mplconfig .venv-pdf/bin/python session7/src/make_pdf.py
.venv/bin/python session7/src/verify.py
