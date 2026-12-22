#!/bin/bash
# 12/22: 같은 배치에서 두 판으로 한 번씩 간 시범 (배치 30개 × 2 = 60개) — 같은 입력에 정답이 둘인 자료. 나머지는 run_1222_heads.sh 와 같다.
cd /home/user/smolVLA
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MUJOCO_GL=egl
R=point_policy/runs/h1222; P=.venv/bin/python; DS=point_policy/data/cube_two_pads/ds60_both.npz
[ -f $DS ] || { $P point_policy/synth_demos.py --task point_policy/task_two_pads.json --n 60 --seed 5 --both --out point_policy/data/cube_two_pads/synth60_both --clear
  $P point_policy/build_dataset.py point_policy/data/cube_two_pads/synth60_both --task point_policy/task_two_pads.json --out $DS | tail -1; }
ev() { $P point_policy/sim_eval.py $1/policy.pt --n 50 --ta $2 --out $1/eval_ta$2.json > $1/eval_ta$2.log 2>&1; echo "$(basename $1) ta$2 $(tail -1 $1/eval_ta$2.log)" >> $R/done_pairs.txt; }
rm -f $R/done_pairs.txt
for s in 0 1; do for h in det diff; do
  O=$R/both_${h}_s$s; mkdir -p $O
  [ -f $O/policy.pt ] || $P point_policy/train.py $DS --out $O --head $h --seed $s > $O/train.log 2>&1
  ( ev $O 0; ev $O 8 ) &
done; done
wait; echo "모두 끝" >> $R/done_pairs.txt
