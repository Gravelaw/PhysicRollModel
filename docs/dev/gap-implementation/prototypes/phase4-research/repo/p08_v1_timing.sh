#!/bin/bash
# Run each packaged v1 RunSpec once through the public command and time it.
# usage: bash p08_v1_timing.sh   (writes out/v1_<name>.result.json and out/p08_v1_timing.txt)
REPO=/home/user/PhysicRollModel
HERE=$(cd "$(dirname "$0")" && pwd)
: > "$HERE/out/p08_v1_timing.txt"
for f in checked_pass schedule_search operating_replay prescribed_transport_t1 torque_driven_span_reel_t2 two_reel_span_t2; do
  s=$(date +%s.%N)
  (cd "$REPO" && PYTHONPATH=$REPO python3 -m physicroll --run-spec scenarios/v1_$f.runspec.json --output "$HERE/out/v1_$f.result.json") > "$HERE/out/v1_$f.log" 2>&1
  rc=$?
  e=$(date +%s.%N)
  echo "$f exit_code $rc seconds $(echo "$e - $s" | bc)" | tee -a "$HERE/out/p08_v1_timing.txt"
done
