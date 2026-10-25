#!/usr/bin/env bash
python scripts/guard/queue.py jobs/sweep_tumble.txt --parallel 1 --min-free-gb 10
exec python scripts/guard/queue.py jobs/sweep_yaw.txt --parallel 1 --min-free-gb 10
