#!/bin/zsh
# wait for the PPC runs, then fit the three held-out models in parallel (4 chains each)
cd ~/Project/bgc-argo-poc-flux-bayes
while pgrep -f ppc_all_draws.py > /dev/null; do sleep 60; done
for m in "skew-normal" "skew-t" "two log-normals"; do
  f=${m// /_}
  nohup python3 -W ignore presentation/scripts_merlin/heldout_rest.py "$m" > presentation/scripts_merlin/logs/heldout_$f.log 2>&1 &
done
wait
