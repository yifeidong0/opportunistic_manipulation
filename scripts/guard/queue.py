"""Memory-aware job queue for experiments. Each job runs through scripts/guard/launch.sh (its own capped unit in
bdex.slice). At most --parallel jobs run at once, and a new job starts only while MemAvailable exceeds --min-free-gb.

  scripts/guard/launch.sh queue-online 1G -- python scripts/guard/queue.py jobs/online.txt --parallel 6
Job file: one job per line, "<name> <mem_max> [--env X] -- <command ...>", '#' comments allowed. Finished jobs are
recorded in <jobfile>.done (resumable: a job already done is skipped). --global-prefix P: --parallel also counts every
active bdex-P* unit started elsewhere (another queue, a manual launch), so several queues never oversubscribe the slice.
"""

import argparse
import shlex
import subprocess
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def mem_available_gb() -> float:
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable:"):
            return int(l.split()[1]) / 1e6
    return 0.0


def n_active(prefix: str) -> int:
    r = subprocess.run(["systemctl", "--user", "list-units", f"bdex-{prefix}*", "--no-legend", "--state=active"], capture_output=True, text=True)
    return sum(1 for l in r.stdout.splitlines() if l.strip())


def active(name: str) -> bool:
    r = subprocess.run(["systemctl", "--user", "is-active", f"bdex-{name}"], capture_output=True, text=True)
    return r.stdout.strip() in ("active", "activating")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jobfile")
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--min-free-gb", type=float, default=8.0)
    ap.add_argument("--global-prefix", default="", help="count every active bdex-<prefix>* unit against --parallel")
    a = ap.parse_args()
    jf = Path(a.jobfile)
    done_f = jf.with_suffix(jf.suffix + ".done")
    done = set(done_f.read_text().split()) if done_f.exists() else set()
    jobs = []
    for l in jf.read_text().splitlines():
        l = l.strip()
        if l and not l.startswith("#"):
            name = l.split()[0]
            if name not in done:
                jobs.append((name, l))
    running = {}
    seen = {n for n, _ in jobs} | done
    while jobs or running:
        for l in jf.read_text().splitlines():          # jobs appended to the file while the queue runs
            l = l.strip()
            if l and not l.startswith("#") and l.split()[0] not in seen:
                jobs.append((l.split()[0], l)); seen.add(l.split()[0])
        for name in list(running):
            if not active(name):
                running.pop(name)
                with done_f.open("a") as f:
                    f.write(name + "\n")
                print(time.strftime("%H:%M:%S"), "finished", name, flush=True)
        busy = lambda: max(len(running), n_active(a.global_prefix)) if a.global_prefix else len(running)
        while jobs and busy() < a.parallel and mem_available_gb() > a.min_free_gb:
            name, line = jobs.pop(0)
            if active(name):          # already running from an earlier queue instance
                running[name] = line
                continue
            subprocess.run([str(REPO / "scripts/guard/launch.sh"), *shlex.split(line)], check=False)
            running[name] = line
            print(time.strftime("%H:%M:%S"), "started", name, f"(free {mem_available_gb():.1f} GB)", flush=True)
            time.sleep(5)             # let the job allocate before judging free memory again
        time.sleep(10)
    print("queue empty", flush=True)


if __name__ == "__main__":
    main()
