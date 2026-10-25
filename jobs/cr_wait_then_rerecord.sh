#!/usr/bin/env bash
while systemctl --user is-active --quiet bdex-queue-cr-diverse; do sleep 60; done
exec python scripts/contact_redistribution/rerecord_videos.py results/contact_redistribution/plans/cube_dc1_jaw_ledge_flipx-90_K1c results/contact_redistribution/plans/cube_dc1_jaw_none_flipx-90_K1c results/contact_redistribution/plans/bar_dc2_jaw_ledge_flipx-90_K1c results/contact_redistribution/plans/cube_dc1_jaw_ledge_flipx-90_c results/contact_redistribution/plans/cube_dc1_jaw_ledge_flipx90_K1c
