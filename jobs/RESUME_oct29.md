# Resume oct29 (state 2026-10-29 12:40)

**Complete:** every CPU experiment, including the extended YCB library comparison (queue E).

**Waiting for the GPU.** Since the PC's suspend, CUDA ("unknown error") and Vulkan ("ErrorInitializationFailed") fail. Fix it with `sudo rmmod nvidia_uvm && sudo modprobe nvidia_uvm`, or reboot. Check with:

```
~/venvs/llm/bin/python -c "import torch; print(torch.cuda.is_available())"
```

Then:

1. **Qwen3-4B on the extended library: the last 5 of 14 prompts.** The run resumes from its output file; finished prompts are skipped.

   ```
   scripts/guard/launch.sh llm-q3-ycb 8G -- env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True ~/venvs/llm/bin/python scripts/crt/design_llm.py --model Qwen/Qwen3-4B-Thinking-2507 --in results/crt/design/prompts_ycb.jsonl --out results/crt/design/llm_Qwen3-4B-Thinking-2507_ycb.jsonl --think 1000 --answer 1500
   ```

   Then:
   - `design_propose.py collect ... --tag q3y`;
   - queue the screens for the new tasks (tile with names, bar, plate) in `jobs/oct29_e.txt`;
   - `design_propose.py jobs jobs/oct29_e.txt --full 1 --prefix o9dfy --arms llm_geom_q3y,llm_named_q3y`;
   - restart queue E.

2. **All rollout videos: 577 of 605 left.**

   ```
   scripts/guard/launch.sh queue-videos-all 1G -- python scripts/guard/queue.py jobs/oct29_videos_all.txt --parallel 6 --global-prefix o9
   ```

   Output: `results/crt/media/all/<task>/<student>__<run>.mp4`. Watch the first few logs (`results/logs/o9ra_*.log`) for Vulkan errors. A failed render is marked done by the queue: remove done entries whose clip is missing before restarting.

3. **Report.** Run `conda run -n opman bash scripts/crt/build_oct29_page.sh "<note>"`, republish `results/oct29_site/index.html` (https://claude.ai/artifact/Bca26qDhqGjPRjkiCoJbud), and commit (never `git commit -a`).
