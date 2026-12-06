#!/usr/bin/env bash
# DRL-urban-planning (tsinghua-fib-lab, MIT) on fwork: three rule baselines, then a
# time-boxed PPO training on the HLG community, then an evaluation of the best checkpoint.
# Expects the repo cloned to ~/experiments/drl-urban-planning/repo. Output: ~/experiments/drl-urban-planning/out/
# The repo ships no trained weights, and its init_plan_*.pickle files are unpickled on load.
set -u
export PATH="$HOME/.local/bin:$PATH"
export OMP_NUM_THREADS=1 MPLBACKEND=Agg
BASE="$HOME/experiments/drl-urban-planning"
OUT="$BASE/out"
TRAIN_SECONDS="${TRAIN_SECONDS:-1500}"
mkdir -p "$OUT"
cd "$BASE" || exit 1

stamp() { date +%s; }

t0=$(stamp)
uv venv -q --allow-existing --python 3.10 venv
# torch from the CPU index alone: with both indexes in one call uv refuses setuptools==59.5.0.
uv pip install -q --python venv/bin/python --index-url https://download.pytorch.org/whl/cpu "torch==1.13.1" \
  && uv pip install -q --python venv/bin/python \
  "numpy<1.24" "scipy<1.11" "pandas<2" "shapely<2" "geopandas<0.13" "fiona<1.10" \
  "osmnx<1.3" "momepy<0.6" "libpysal<4.8" "networkx<3" "matplotlib<3.8" "mapclassify<2.6" \
  "setuptools==59.5.0" absl-py PyYAML folium setproctitle tensorboard "pygad<3.1" "protobuf<4"
rc=$?
echo "install_exit=$rc install_s=$(( $(stamp) - t0 ))"
[ "$rc" -eq 0 ] || exit 1

cd repo || exit 1
PY="$BASE/venv/bin/python"

for agent in rule-centralized rule-decentralized gsca; do
  t0=$(stamp)
  "$PY" -m urban_planning.eval --cfg hlg --global_seed 111 --agent "$agent" --root_dir "$OUT" \
    > "$OUT/eval-$agent.log" 2>&1
  echo "eval $agent exit=$? s=$(( $(stamp) - t0 ))"
  tail -4 "$OUT/eval-$agent.log"
done

t0=$(stamp)
timeout "$TRAIN_SECONDS" "$PY" -m urban_planning.train --cfg hlg --global_seed 111 --num_threads 8 \
  --root_dir "$OUT" > "$OUT/train.log" 2>&1
echo "train exit=$? (124 = stopped by the time box) s=$(( $(stamp) - t0 ))"
grep -c "eval_R" "$OUT/train.log"
grep "eval_R" "$OUT/train.log" | head -3
grep "eval_R" "$OUT/train.log" | tail -3

t0=$(stamp)
"$PY" -m urban_planning.eval --cfg hlg --global_seed 111 --agent rl-sgnn --iteration best --root_dir "$OUT" \
  > "$OUT/eval-rl-sgnn.log" 2>&1
echo "eval rl-sgnn exit=$? s=$(( $(stamp) - t0 ))"
tail -4 "$OUT/eval-rl-sgnn.log"
