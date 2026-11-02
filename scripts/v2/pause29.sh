#!/usr/bin/env bash
# Stop every Phase 2.9 unit on purpose. Finished scenes and cells stay on disk; resume with scripts/v2/resume29.sh.
systemctl --user stop 'bdex-p29_queue' ; systemctl --user stop 'bdex-p29*'
