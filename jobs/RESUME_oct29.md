# Resume oct29 (paused 2026-10-29 09:10 for a PC shutdown)

All queues are resumable: finished jobs are in `jobs/<file>.done`, and interrupted jobs re-run from scratch.

**Remaining work, in order:**

1. **Extended-library screens and full runs** (Qwen2.5 and random designs on E1–E5 + YCB Y1–Y9). The 5 interrupted plate screens re-run.

   ```
   scripts/guard/launch.sh queue-oct29e 1G -- python scripts/guard/queue.py jobs/oct29_e.txt --parallel 5 --global-prefix o9
   ```

   When the screens are done, add the full runs (repeat until it reports 0 new jobs):

   ```
   PYTHONPATH=src conda run -n opman python scripts/crt/design_propose.py jobs jobs/oct29_e.txt --full 1 --prefix o9dfy --arms randomy,llm_geom_q25y,llm_named_q25y
   ```

2. **Qwen3-4B on the extended library.** It crashed with a CUDA "unspecified launch failure" after 9 of 14 prompts; it resumes from its output file.

   ```
   scripts/guard/launch.sh llm-q3-ycb 8G -- env PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True ~/venvs/llm/bin/python scripts/crt/design_llm.py --model Qwen/Qwen3-4B-Thinking-2507 --in results/crt/design/prompts_ycb.jsonl --out results/crt/design/llm_Qwen3-4B-Thinking-2507_ycb.jsonl --think 1000 --answer 1500
   ```

   Then collect the designs and queue their screens and full runs:
   - `design_propose.py collect results/crt/design/llm_Qwen3-4B-Thinking-2507_ycb.jsonl --tag q3y`;
   - screens: the same `o9dy_` job lines as in `jobs/oct29_e.txt`, for the arms `llm_geom_q3y` and `llm_named_q3y`;
   - full runs: `jobs ... --full 1 --prefix o9dfy --arms llm_geom_q3y,llm_named_q3y`.

3. **All rollout videos.** 605 nominal-rollout clips: oct29 runs first, then oct28. Output goes to `results/crt/media/all/<task>/<student>__<run>.mp4`.

   ```
   scripts/guard/launch.sh queue-videos-all 1G -- python scripts/guard/queue.py jobs/oct29_videos_all.txt --parallel 6 --global-prefix o9
   ```

4. **Report.**
   - Replace the status text in `docs/oct29/ycb_text.md` with the results.
   - Run `conda run -n opman bash scripts/crt/build_oct29_page.sh "<date note>"`.
   - Republish `results/oct29_site/index.html` (same path → https://claude.ai/artifact/Bca26qDhqGjPRjkiCoJbud).
   - Commit (never `git commit -a`; CLAUDE.md has uncommitted user edits).
