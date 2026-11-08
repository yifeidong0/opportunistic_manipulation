# Phase 3.2 videos and figures (copies; the page is rebuilt from results/phase_3_2)

Artifact pages: main https://claude.ai/artifact/8NyTxdxm7C8KKV5gpVCEvk (version 5, 2026-11-08 19:58), companion (frozen-tool mosaic) https://claude.ai/artifact/UwyPtJYyJaoAqYxUKZsQTG (version 4). Report: docs/cross_effector_wm_3_2/REPORT_32.md. All rollout videos at original simulation speed (1.0×), native resolution; QA scripts/v32/qa32.py 587/587.

| file | page section | source |
|---|---|---|
| mosaic_physical.mp4 (+ .json spec, .jpg) | main page, "Overall rollouts" (published as 16 stream-copied parts) | results/phase_3_2/videos/mosaic_physical.mp4 — 26.2 min, 2610×1440, CRF 23; stacked from the nine physical panels (scripts/v32/stack32.sh) |
| mosaic_frozen.mp4 (+ .json, .jpg) | companion page | results/phase_3_2/videos/mosaic_frozen.mp4 — same pair ids and slot timing |
| full_quality/mosaic_{physical,frozen}_crf20.mp4 | not published (size) | the CRF 20 stacks the page versions were re-encoded from |
| panels/panel_{physical,frozen}_{reorientation,reposition,repose}_{0,1,2}.mp4 (+ .json) | individual 3×3 cells (870×480, 26.2 min each); columns 0 = seen grasp, conventional end; 1 = seen grasp, other end / both ends; 2 = held-out grasp family | results/phase_3_2/videos/panels |
| affordance_ends.mp4 (+ .json, .jpg) | main page, "By grasp family / affordance" (5 parts) | results/phase_3_2/videos/affordance_ends.mp4 — 14.3 min, 1740×480; per tool, conventional end vs other end, same scene, physical grasp |
| wm_tool_object_prediction.mp4 (+ .json, .jpg) | main page, "World model W32" | results/phase_3_2/videos/wm_tool_object_prediction.mp4 — 63 s, 14 validation windows, one per tool (scripts/v32/wmclip32.py) |
| figures/grasp_synthesis_*.png | main page, "Tool categories and grasp banks" | results/phase_3_2/figures (scripts/v32/atlas32.py) |

Mosaics are curated qualitative evidence (selection rule in scripts/v32/mosaic32.py), never a rate; every slot is a counted evaluation record in results/phase_3_2/eval/w32/{physical,frozen}.
