#!/bin/bash
# Launch all 15 mirror jobs in parallel on Kaggle (CPU, internet on). Output per job in runs/<job>/
cd "$(dirname "$0")"
for f in jobs/mirror_*.py; do
  n=$(basename $f .py); slug=$(echo $n | tr '_' '-')
  LAB_RUN_OUT=runs/$n nohup python3 kaggle_run.py run --slug $slug --script $f --internet --timeout 14400 > runs/$n.out 2>&1 &
done
wait
