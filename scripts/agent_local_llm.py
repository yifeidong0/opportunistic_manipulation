"""Step 2 (bdex-gs env, GPU): run a local open LLM (no API key) on the dumped scene descriptions.
  python scripts/agent_local_llm.py --model Qwen/Qwen2.5-7B-Instruct --in results/agent/scenes.jsonl
-> results/agent/local_<model>.jsonl (raw text, parsed JSON or the parse error, timing)
Greedy decoding; the JSON schema is given in the prompt; one repair round if the JSON does not parse or lacks keys.
Does not import the bdex package (the simulator is not installed in this env)."""
import argparse, json, re, time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
ap.add_argument("--in", dest="inp", default="results/agent/scenes.jsonl")
ap.add_argument("--max-new", type=int, default=2200)
a = ap.parse_args()
tok = AutoTokenizer.from_pretrained(a.model)
q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4")
model = AutoModelForCausalLM.from_pretrained(a.model, quantization_config=q, device_map="cuda:0", low_cpu_mem_usage=True)
model.eval()
REQ = None


def ask(system, user):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    ids = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt").to("cuda:0")
    with torch.no_grad():
        out = model.generate(ids, max_new_tokens=a.max_new, do_sample=False, temperature=None, top_p=None, top_k=None)
    return tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True)


def parse(text, schema):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None, "no JSON object found"
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, f"invalid JSON: {e}"
    if "stages" not in d or not isinstance(d["stages"], list) or not d["stages"]:
        return None, "missing non-empty 'stages' array"
    req = schema["properties"]["stages"]["items"]["required"]
    for i, s in enumerate(d["stages"]):
        miss = [k for k in req if k not in s]
        if miss:
            return None, f"stage {i} missing keys {miss}"
    return d, None


name = a.model.split("/")[-1]
dest = Path(a.inp).parent / f"local_{name}.jsonl"
done = set()
if dest.exists():
    done = {(json.loads(l)["task"], json.loads(l)["seed"]) for l in dest.read_text().splitlines() if l.strip()}
for l in Path(a.inp).read_text().splitlines():
    r = json.loads(l)
    if (r["task"], r["seed"]) in done:
        continue
    schema_txt = json.dumps(r["schema"])
    user = (r["description"] + "\n\nReturn ONLY one JSON object that conforms to this JSON schema (no prose, no markdown):\n"
            + schema_txt)
    t0 = time.time()
    text = ask(r["system"], user)
    d, err = parse(text, r["schema"])
    repaired = False
    if d is None:
        text2 = ask(r["system"], user + f"\n\nYour previous answer was rejected: {err}. Return the corrected JSON object only.")
        d, err2 = parse(text2, r["schema"])
        repaired, text, err = True, text2, (err2 if d is None else None)
    rec = dict(task=r["task"], seed=r["seed"], model=a.model, output=d, error=err, repaired=repaired, raw=text[:6000],
               seconds=round(time.time() - t0, 1))
    with dest.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print(r["task"], r["seed"], "ok" if d else f"FAIL {err}", rec["seconds"], "s", flush=True)
