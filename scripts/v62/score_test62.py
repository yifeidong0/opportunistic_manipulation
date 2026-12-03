"""Score TEST62 runs: per split the first 72 trials with a valid goal (TEST62 order); paired exact McNemar of the first tag against each other tag.
   python scripts/v62/score_test62.py TAG_A TAG_B ...   (check 12-03: reproduces E21h1_P62_l1fm_s1 209 / 360 and E16h1_F62m_s1 223 / 360, 24 / 38)"""
import json,sys
from math import comb
from pathlib import Path
CK=Path("results/phase_6_1/checks"); T=json.load(open('docs/cross_effector_wm_6_2/TEST62.json'))['trials']
def row(tag,e):
    f=CK/tag/e["suite"]/e["cell"]/e["task"]/"W61"/f"root_{e['root']:03d}.json"
    if not f.exists(): return None
    r=json.loads(f.read_text()); gv=(r.get("phase61") or {}).get("goal_validity") or {}
    return dict(valid=bool(gv.get("valid", r.get("status")=="DONE")) and r.get("status")=="DONE", success=bool(r.get("success")))
def score(tag):
    out={}; G=list(dict.fromkeys(e['group'] for e in T))
    for g in G:
        k=0
        for e in T:
            if e['group']!=g or k>=72: continue
            r=row(tag,e)
            if r and r['valid']: k+=1; out[(g,e['root'],e['task'],e['cell'])]=r['success']
    return out,G
def mc(x,y):
    n=x+y; return min(1,2*sum(comb(n,i) for i in range(min(x,y)+1))/2**n) if n else 1
tags=sys.argv[1:]; S={}
for t in tags:
    S[t],G=score(t); print(t, sum(S[t].values()),'/',len(S[t]), {g:sum(v for k,v in S[t].items() if k[0]==g) for g in G})
a=tags[0]
for t in tags[1:]:
    c=set(S[a])&set(S[t]); x=sum(S[a][k] and not S[t][k] for k in c); y=sum(S[t][k] and not S[a][k] for k in c)
    print(f"{a}-only {x} / {t}-only {y} on {len(c)} common, p = {mc(x,y):.3g}")
