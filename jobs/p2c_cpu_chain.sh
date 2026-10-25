#!/usr/bin/env bash
# clean P2 on the CPU pool as soon as the first-pass CPU queue is done (the GPU replicate, tag _p2cg, follows the first-pass GPU queue)
while systemctl --user is-active --quiet bdex-queue-p2-tumble-b; do sleep 30; done
exec python scripts/guard/queue.py jobs/p2c_cpu.txt --parallel 1 --min-free-gb 10
