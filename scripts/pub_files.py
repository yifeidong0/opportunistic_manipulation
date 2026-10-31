"""Publish file lists for a phase page from its media.json: python scripts/pub_files.py <site dir> <part 1..n> [--per 240] -> JSON {published path: source path}
Part 1 always carries data/*.json, the showcase and play clips; galleries are split over parts in media.json order."""
import json, sys, os
site = sys.argv[1]; part = int(sys.argv[2]); per = int(sys.argv[sys.argv.index("--per") + 1]) if "--per" in sys.argv else 240
m = json.load(open(f"{site}/data/media.json"))
head = {"data/metrics.json": f"{site}/data/metrics.json", "data/media.json": f"{site}/data/media.json"}
def add(d, c):
    for k in ("src", "poster"):
        if c.get(k) and os.path.exists(f"{site}/{c[k]}"):
            d[c[k]] = f"{site}/{c[k]}"
for c in (m.get("showcase") or {}).values(): add(head, c)
for cl in (m.get("play_clips") or {}).values():
    for c in cl: add(head, c)
rest = {}
mpc = int(sys.argv[sys.argv.index("--max-per-cell") + 1]) if "--max-per-cell" in sys.argv else 2
for cl in (m.get("gallery") or {}).values():
    sel_c = cl if len(cl) <= mpc else ([cl[0]] + cl[-(mpc - 1):] if mpc > 1 else [cl[0]])     # first success + last (failure) per cell: 511 files per artifact version
    for c in sel_c: add(rest, c)
# published media.json: galleries trimmed to the clips that are actually uploaded (so the page never references a missing file)
trim = dict(m); trim["gallery"] = {k: [c for c in cl if c.get("src") in rest] for k, cl in (m.get("gallery") or {}).items()}
tp = f"/tmp/claude-1000/-home-yif-Documents-KTH-git-opportunistic-manipulation/08c1b6d6-7da6-4d57-8f5b-4a696c16d22b/scratchpad/media_{os.path.basename(site)}.json"
json.dump(trim, open(tp, "w")); head["data/media.json"] = tp
items = list(rest.items()); budget1 = per - len(head)
parts = [dict(head, **dict(items[:budget1]))] + [dict(items[i:i + per]) for i in range(budget1, len(items), per)]
sel = parts[part - 1] if part - 1 < len(parts) else {}
json.dump(sel, open(f"/tmp/claude-1000/-home-yif-Documents-KTH-git-opportunistic-manipulation/08c1b6d6-7da6-4d57-8f5b-4a696c16d22b/scratchpad/pub_{os.path.basename(site)}_{part}.json", "w"))
print(f"part {part}/{len(parts)}: {len(sel)} files, {round(sum(os.path.getsize(v) for v in sel.values())/1e6,1)} MB")
