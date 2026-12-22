#!/bin/bash
# 12/22: 같은 점·같은 몸통, 동작 만드는 방식만 비교 (det = 논문 Point Policy, diff = Diffusion Policy 식)
# 과제 둘: one = 판 하나 (정답 하나, 12/11 자료 40개), two = 똑같은 판 둘 (시범은 반반, 60개)
# GPU 는 한 번에 하나만 쓴다 (다른 평가가 같이 돌아서). 평가는 처음 보는 50장면.
cd /home/user/smolVLA
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MUJOCO_GL=egl
R=point_policy/runs/h1222; P=.venv/bin/python
declare -A D=([one]=point_policy/data/cube_to_pad/synth_curl/ds_v1m_paper9.npz [two]=point_policy/data/cube_two_pads/ds60.npz)
ev() { $P point_policy/sim_eval.py $1/policy.pt --n 50 --ta $2 --out $1/eval_ta$2.json > $1/eval_ta$2.log 2>&1; echo "$(basename $1) ta$2 $(tail -1 $1/eval_ta$2.log)" >> $R/done.txt; }
one() { # 과제 머리 seed
  O=$R/$1_$2_s$3; mkdir -p $O
  [ -f $O/policy.pt ] || $P point_policy/train.py ${D[$1]} --out $O --head $2 --seed $3 > $O/train.log 2>&1
  ( ev $O 0; ev $O 8 ) &
}
rm -f $R/done.txt
for s in 0 1; do one two diff $s; one two det $s; one one diff $s; one one det $s; done
wait; echo "모두 끝" >> $R/done.txt
