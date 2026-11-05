"""Memory / clock telemetry for Phase 2.13 jobs: a daemon thread appends RSS, cgroup memory, elapsed time and the job's tick counter to a CSV
every 30 s; a memory gate the job polls between scenes (ratio of the job's cgroup memory.current to memory.max) decides flush / stop."""
from __future__ import annotations

import os, threading, time
from pathlib import Path


def _read(p):
    try:
        return Path(p).read_text().strip()
    except Exception:
        return None


def cgroup_mem():
    """(current bytes, max bytes or None) of this process's cgroup v2."""
    cg = _read("/proc/self/cgroup"); base = None
    if cg:
        for l in cg.splitlines():
            if l.startswith("0::"):
                base = "/sys/fs/cgroup" + l[3:]
    if base is None:
        return None, None
    cur = _read(f"{base}/memory.current"); mx = _read(f"{base}/memory.max")
    return (int(cur) if cur and cur.isdigit() else None), (int(mx) if mx and mx.isdigit() else None)


def rss_mb():
    try:
        for l in open("/proc/self/status"):
            if l.startswith("VmRSS:"):
                return int(l.split()[1]) / 1024.0
    except Exception:
        pass
    return 0.0


def mem_ratio():
    cur, mx = cgroup_mem()
    if cur is None or mx is None:
        return 0.0
    return cur / max(mx, 1)


class Telemetry:
    def __init__(self, path, job, t0=None):
        self.path = Path(path); self.job = job; self.t0 = t0 or time.time(); self.ticks = 0; self.note = ""; self.peak = 0.0; self._stop = False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("time,job,elapsed_s,rss_mb,cg_cur_mb,cg_max_mb,ticks,note\n")
        self.th = threading.Thread(target=self._loop, daemon=True); self.th.start()

    def _loop(self):
        while not self._stop:
            self.sample(); time.sleep(30)

    def sample(self):
        r = rss_mb(); self.peak = max(self.peak, r); cur, mx = cgroup_mem()
        with self.path.open("a") as f:
            f.write(f"{time.strftime('%H:%M:%S')},{self.job},{time.time() - self.t0:.0f},{r:.0f},{(cur or 0) / 1e6:.0f},{(mx or 0) / 1e6:.0f},{self.ticks},{self.note}\n")

    def stop(self):
        self._stop = True; self.sample()
