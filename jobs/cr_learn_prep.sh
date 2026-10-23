#!/usr/bin/env bash
# demos (CPU) -> BC (GPU, small) -> launch the RL queue
set -euo pipefail
export PYTHONPATH=src:scripts/contact_redistribution
python scripts/contact_redistribution/generate_student_demos.py --plans results/contact_redistribution/plans/cuboid_01_jaw_wall/plans.json --method functional --cap 12 --max-tries 48
python scripts/contact_redistribution/bc.py --demos results/contact_redistribution/demos/cuboid_01_jaw --out results/contact_redistribution/rl/bc/bc.pt --iters 4000
scripts/guard/launch.sh queue-cr-rl 1G -- python scripts/guard/queue.py jobs/cr_rl.txt --parallel 1 --min-free-gb 6
