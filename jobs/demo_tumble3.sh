#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-demo-tumble; do sleep 5; done
bash jobs/demo_tumble.sh
echo DEMO3_DONE
