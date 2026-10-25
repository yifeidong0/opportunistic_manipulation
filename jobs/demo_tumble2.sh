#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-perturb-s1; do sleep 10; done
bash jobs/demo_tumble.sh
