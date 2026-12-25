#!/bin/sh
# A serial, offline run. Fetch parquet files and install the reader separately.
set -eu
cd "$(dirname "$0")/.."
export UV_THREADPOOL_SIZE=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
# CPU time ceiling in seconds for each child, not a wall-clock timer.
ulimit -t 25
mkdir -p results demo
python3 -I -B tests/test_study.py
node --single-threaded --v8-pool-size=1 --max-old-space-size=160 scripts/prepare.mjs
python3 -I -B scripts/study.py
python3 -I -B scripts/independent.py > results/independent.json
python3 -B scripts/diagnose.py
python3 -I -B scripts/verify.py
