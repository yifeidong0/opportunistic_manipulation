#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-mp2; do sleep 30; done
exec python scripts/guard/queue.py jobs/mp3.txt --parallel 1 --min-free-gb 8
