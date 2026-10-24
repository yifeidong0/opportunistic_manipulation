#!/bin/bash
# Sequential planning queue for the Arrhenius login node (CPU PhysX pool). Run: nohup bash jobs/cr_cluster_queue.sh > results/logs/cr_queue.log 2>&1 &
cd "$(dirname "$0")/.."
source scripts/contact_redistribution/env_cluster.sh
export BDEX_WORKERS=${BDEX_WORKERS:-16}
run() { name=$1; shift; echo "=== $(date '+%F %T') START $name"; nice -n 10 python scripts/contact_redistribution/plan_and_rollout.py --backend cpu "$@" > results/logs/cr_$name.log 2>&1; echo "=== $(date '+%F %T') END $name exit $?"; }
run c1_spat   --cuboid cuboid_01 --effector tool:033_spatula --wall wall --methods functional goal_only
run c1_jaw    --cuboid cuboid_01 --effector jaw --wall wall
run c1_spoon  --cuboid cuboid_01 --effector tool:031_spoon --wall wall --methods functional goal_only
run c1_knife  --cuboid cuboid_01 --effector tool:032_knife --wall wall --methods functional goal_only
run c2_jaw    --cuboid cuboid_02 --effector jaw --wall wall
run c2_spat   --cuboid cuboid_02 --effector tool:033_spatula --wall wall --methods functional goal_only
run c1_goal2x --cuboid cuboid_01 --effector jaw --wall wall --methods goal_only --iters 12 --tag _goal2x --no-video
run c2_goal2x --cuboid cuboid_02 --effector jaw --wall wall --methods goal_only --iters 12 --tag _goal2x --no-video
run c1_180    --cuboid cuboid_01 --effector jaw --wall wall --methods functional goal_only --goal-yaw 180 --K 3 --tag _180 --teacher results/contact_redistribution/teacher/synthetic_cuboid_01_180
run c2_180    --cuboid cuboid_02 --effector jaw --wall wall --methods functional goal_only --goal-yaw 180 --K 3 --tag _180 --teacher results/contact_redistribution/teacher/synthetic_cuboid_02_180
run c1_real   --cuboid cuboid_01 --effector jaw --wall wall --methods functional trajectory_only direct_contact --teacher results/contact_redistribution/teacher/video_01 --tag _real1 --no-video
run c2_real   --cuboid cuboid_02 --effector jaw --wall wall --methods functional trajectory_only direct_contact --teacher results/contact_redistribution/teacher/video_02 --tag _real2 --no-video
run c1_nowall --cuboid cuboid_01 --effector jaw --wall none --methods functional goal_only --no-video
run c2_nowall --cuboid cuboid_02 --effector jaw --wall none --methods functional goal_only --no-video
echo "=== $(date '+%F %T') QUEUE DONE"
