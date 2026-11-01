#!/usr/bin/env bash
until ! systemctl --user is-active -q bdex-v2_gso; do sleep 20; done
exec python scripts/v2/audit_assets.py
