"""Phase 5.4 Gate 0 storage cleanup (CLAUDE_INSTRUCTIONS_54.md §17). Dry run by default.

Candidate classes (Phase 4 and earlier only; results/phase_5* is never touched):
  optimizer_state  : files named optimizer.pt (optimizer states of closed models; the model weights next to them are kept)
  raw_play_npz     : *.npz under a raw-data folder (play / practice / conf* / iter / ood* / segments / cache / shards / snapshots / data)
                     whose metrics, tables and final videos already exist; per-trial evaluation logs (eval / gate / analysis / mpc) are kept
Protected (never a candidate): docs/, interesting_results/, code, every .json/.md/.csv/.txt/.png/.mp4/.html, every model weight file,
  results/phase_3_8/models/l1_38b/**, results/phase_3_11/models/l1_G2_s0/**, results/phase_4_1/models/.pause, symlinks, files whose real path
  leaves the allowed roots, files referenced literally (full relative path) in docs/ scripts/ src/ jobs/ AGENTS.md CLAUDE.md, files under a
  directory referenced by current Phase 5.x code, files modified in the last 24 h.

  python scripts/v54/prune54.py                  # dry run: inventory + prune_candidates.tsv + summary.md (no deletion)
  python scripts/v54/prune54.py --manifest       # also write the immutable deletion manifest (sha256 of every file)
  python scripts/v54/prune54.py --apply MANIFEST # delete exactly the files listed in MANIFEST (re-verifies size + sha256 first)
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/phase_5_4/storage"
RAW_DIRS = re.compile(r"/(play|practice|conf\d*|iter|ood\d*|segments|cache|shards?|snapshots?|snaps|data)(/|$)")
KEEP_DIRS = re.compile(r"/(models?|registry|splits?|eval|gate|analysis|figs?|mpc|site|artifact|videos?)(/|$)")
PROTECT_PREFIX = ("results/phase_3_8/models/l1_38b/", "results/phase_3_11/models/l1_G2_s0/", "results/phase_4_1/models/.pause")
REF_SOURCES = ["docs", "scripts", "src", "jobs", "AGENTS.md", "CLAUDE.md"]
CURRENT_CODE = ["scripts/v5", "scripts/v51", "scripts/v52", "scripts/v53", "scripts/v54", "src/opportunistic_play/phase5",
                "src/opportunistic_play/phase51", "src/opportunistic_play/phase52", "src/opportunistic_play/phase54"]
TEXT_EXT = {".py", ".sh", ".md", ".txt", ".json", ".yaml", ".yml", ".tex", ".toml", ".cfg", ".ini", ".html"}


def old_roots():
    return sorted(p for p in (ROOT / "results").iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith("phase_5"))


def corpus(paths, max_bytes=5_000_000):
    """Concatenated text of every text file under the given paths (used for literal path-reference checks)."""
    chunks = []
    for s in paths:
        p = ROOT / s
        files = [p] if p.is_file() else (p.rglob("*") if p.is_dir() else [])
        for f in files:
            if f.is_file() and f.suffix in TEXT_EXT and f.stat().st_size <= max_bytes and "__pycache__" not in f.parts:
                try:
                    chunks.append(f.read_text(errors="ignore"))
                except OSError:
                    pass
    return "\n".join(chunks)


def classify(rel, name):
    if rel.startswith(PROTECT_PREFIX):
        return None
    if name == "optimizer.pt":
        return "optimizer_state"
    if name.endswith(".npz") and RAW_DIRS.search("/" + rel) and not KEEP_DIRS.search("/" + rel):
        return "raw_play_npz"
    return None


def sha256(p, buf=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(buf)
            if not b:
                return h.hexdigest()
            h.update(b)


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w") as f:
        f.write(text); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)


def disk_report():
    df = subprocess.run(["df", "-h", str(ROOT)], capture_output=True, text=True).stdout
    du = subprocess.run(["du", "-s", "--block-size=1M"] + [str(p) for p in sorted((ROOT / "results").iterdir()) if p.is_dir()], capture_output=True, text=True).stdout
    return df + "\n" + du


def scan():
    tok = re.compile(r"results/[A-Za-z0-9_./{}*-]+")
    refs_all = set(m.rstrip("./") for m in tok.findall(corpus(REF_SOURCES)))
    cur_dirs = set(m.rstrip("./") for m in tok.findall(corpus(CURRENT_CODE)))
    cur_dirs = {d for d in cur_dirs if not d.startswith("results/phase_5") and "{" not in d and "*" not in d}
    now = time.time(); rows = []; skipped = {}
    for r in old_roots():
        for dp, dn, fn in os.walk(r, followlinks=False):
            for n in fn:
                p = Path(dp) / n; rel = str(p.relative_to(ROOT))
                cls = classify(rel, n)
                if cls is None:
                    continue
                why = None
                if p.is_symlink():
                    why = "symlink"
                elif not str(p.resolve()).startswith(str(r.resolve()) + os.sep):
                    why = "realpath outside allowed root"
                elif rel in refs_all:
                    why = "literal path reference"
                elif any(rel == d or rel.startswith(d + "/") for d in cur_dirs):
                    why = "directory referenced by current Phase 5.x code"
                elif now - p.stat().st_mtime < 86400:
                    why = "modified in the last 24 h"
                st = p.stat()
                if why:
                    skipped[why] = skipped.get(why, 0) + 1
                    continue
                rows.append(dict(path=rel, cls=cls, size=st.st_size, mtime=datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"), phase=rel.split("/")[1]))
    return rows, skipped


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", action="store_true"); ap.add_argument("--apply", default=None)
    a = ap.parse_args(); OUT.mkdir(parents=True, exist_ok=True)
    if a.apply:
        return apply(Path(a.apply))
    rows, skipped = scan()
    tsv = "path\tclass\tsize_bytes\tmtime\tphase\n" + "".join(f"{r['path']}\t{r['cls']}\t{r['size']}\t{r['mtime']}\t{r['phase']}\n" for r in rows)
    atomic_write(OUT / "prune_candidates.tsv", tsv)
    by = {}
    for r in rows:
        k = (r["phase"], r["cls"]); by[k] = [by.get(k, [0, 0])[0] + 1, by.get(k, [0, 0])[1] + r["size"]]
    L = [f"# Prune candidates (dry run) — {datetime.datetime.now().isoformat(timespec='seconds')}", "",
         f"Candidates: {len(rows)} files, {sum(r['size'] for r in rows) / 1e9:.2f} GB. Skipped by protection rules: {json.dumps(skipped)}.", "",
         "| phase folder | class | files | GB |", "|---|---|---:|---:|"]
    L += [f"| {k[0]} | {k[1]} | {v[0]} | {v[1] / 1e9:.2f} |" for k, v in sorted(by.items(), key=lambda kv: -kv[1][1])]
    L += ["", "## Disk before", "```", disk_report(), "```"]
    atomic_write(OUT / "prune_summary.md", "\n".join(L) + "\n"); print("\n".join(L[:4]))
    if a.manifest:
        stamp = datetime.datetime.now().strftime("%Y%m%dT%H%M%S"); man = OUT / f"deletion_manifest_{stamp}.tsv"
        lines = ["path\tclass\tsize_bytes\tmtime\tsha256"]
        for i, r in enumerate(rows):
            lines.append(f"{r['path']}\t{r['cls']}\t{r['size']}\t{r['mtime']}\t{sha256(ROOT / r['path'])}")
            if i % 20000 == 0:
                print(f"hashed {i}/{len(rows)}", flush=True)
        atomic_write(man, "\n".join(lines) + "\n"); os.chmod(man, 0o444); print("manifest", man)


def apply(man):
    running = subprocess.run(["systemctl", "list-units", "--no-legend", "--state=running", "bdex-*"], capture_output=True, text=True).stdout
    live = [l.split()[0] for l in running.splitlines() if l.strip() and "thermal" not in l]
    if live:
        sys.exit(f"refusing to apply: running units {live}")
    rows = [l.split("\t") for l in man.read_text().splitlines()[1:] if l.strip()]
    log = OUT / (man.stem + "_applied.json"); done = []; failed = []; freed = 0; before = disk_report()
    for path, cls, size, mtime, digest in rows:
        p = ROOT / path
        try:
            if p.is_symlink() or not p.is_file():
                failed.append([path, "missing or not a regular file"]); continue
            if p.stat().st_size != int(size) or sha256(p) != digest:
                failed.append([path, "size or sha256 changed since manifest"]); continue
            os.remove(p); done.append(path); freed += int(size)
        except OSError as e:
            failed.append([path, str(e)])
    rec = dict(manifest=str(man.resolve().relative_to(ROOT)), applied_at=datetime.datetime.now().isoformat(timespec="seconds"), deleted=len(done), failed=failed,
               deleted_bytes=freed, status="complete" if not failed else "complete_with_failures", disk_before=before, disk_after=disk_report())
    atomic_write(log, json.dumps(rec, indent=1)); print(f"deleted {len(done)} files, {freed / 1e9:.2f} GB; failed {len(failed)}")


if __name__ == "__main__":
    main()
