"""Paired comparison of dev runs on the trials all of them finished: python scripts/p28_pair.py dev2/a dev2/b ..."""
import collections, glob, json, sys
R = {}; X = set(json.load(open("docs/cross_object_2_8/EXCLUDED.json"))["objects"])                # round cans are out of the benchmark from 2026-11-01
for r in sys.argv[1:]:
    D = {}
    for f in glob.glob(f"results/oplay28/{r}/*/*/eval.json"):
        o, t = f.split("/")[-3:-1]
        for x in json.load(open(f))["trials"]:
            if not x["invalid_start"] and o not in X:
                D[(o, t, x["goal"], x["k"])] = x
    R[r] = D
com = set.intersection(*[set(v) for v in R.values()]); print("common trials", len(com))
for r, D in R.items():
    C = collections.Counter(); ok = [k for k in com if D[k]["success30"]]
    for k in ok:
        C[k[2]] += 1
    n = max(1, len(com)); O = collections.Counter(k[0][:10] for k in ok)
    print(f"{r}: {len(ok)}/{len(com)} {dict(C)} held {sum(D[k]['th_final_deg'] <= 30 for k in ok)} contact {sum(D[k]['contact_ticks'] for k in com) / n:.0f} lost {sum(D[k]['reason'] == 'cube_lost' for k in com)} ws {sum(D[k]['reason'] == 'tcp_out_of_workspace' for k in com)} {dict(O)}")
