"""Language-model design proposer (oct29), run in the LLM venv (~/venvs/llm: bdex-gs torch + transformers 4.56), GPU, 4-bit.

  ~/venvs/llm/bin/python scripts/crt/design_llm.py --model Qwen/Qwen3-8B --in results/crt/design/prompts.jsonl \
      --out results/crt/design/llm_Qwen3-8B.jsonl [--samples 1]

Thinking mode (Qwen3 chat template, enable_thinking=True) with sampling as the model card recommends (T 0.6, top-p 0.95,
top-k 20); the thinking is cut at --think tokens: then "</think>" is appended and the answer generated with up to --answer
tokens (budget forcing). --think 0: a model without thinking (e.g. Qwen2.5-7B-Instruct, greedy-free sampling as above). Raw text, token counts and wall clock per prompt go to --out (resumable: done (task, arm, sample)
skipped). Parsing and validation: scripts/crt/design_propose.py collect. Does not import bdex (no simulator in this env)."""
import argparse
import json
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="Qwen/Qwen3-8B")
ap.add_argument("--in", dest="inp", default="results/crt/design/prompts.jsonl")
ap.add_argument("--out", default="results/crt/design/llm_Qwen3-8B.jsonl")
ap.add_argument("--samples", type=int, default=1)
ap.add_argument("--think", type=int, default=5000)
ap.add_argument("--answer", type=int, default=1800)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.model)
# lm_head stays in fp16 (bitsandbytes default; quantizing it breaks tied embeddings, e.g. Qwen3-4B, and Qwen3-8B with it
# quantized still ran out of memory on the 8 GB laptop GPU it shares with the simulator workers' CUDA contexts)
q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
model = AutoModelForCausalLM.from_pretrained(a.model, quantization_config=q, device_map="cuda:0", low_cpu_mem_usage=True, dtype=torch.float16)
model.eval()
print("loaded", a.model, "GPU GB %.1f" % (torch.cuda.memory_allocated() / 1e9), flush=True)
END = tok.convert_tokens_to_ids("</think>") if a.think else None


def gen(ids, n, seed):
    torch.manual_seed(seed)
    with torch.no_grad():
        out = model.generate(ids, max_new_tokens=n, do_sample=True, temperature=0.6, top_p=0.95, top_k=20, pad_token_id=tok.eos_token_id)
    return out[0, ids.shape[1]:]


done = set()
if Path(a.out).exists():
    for l in open(a.out):
        r = json.loads(l); done.add((r["task"], r["arm"], r["sample"]))
rows = [json.loads(l) for l in open(a.inp)]
for k in range(a.samples):
    for r in rows:
        if (r["task"], r["arm"], k) in done:
            continue
        msgs = [{"role": "system", "content": r["system"]}, {"role": "user", "content": r["user"]}]
        text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=True)
        ids = tok(text, return_tensors="pt").input_ids.to("cuda:0")
        t0 = time.time(); seed = 1000 * k + sum(map(ord, r["task"] + r["arm"]))
        o1 = gen(ids, a.think + a.answer, seed); forced = False
        if a.think == 0:                                # model without a thinking mode (--think 0): the answer only
            raw = tok.decode(o1, skip_special_tokens=True); n_tok = int(len(o1))
        elif END not in o1.tolist():                      # thinking not finished: close it and ask for the answer
            forced = True
            o1 = o1[: a.think]
            tail = tok("\n</think>\n\n", return_tensors="pt", add_special_tokens=False).input_ids.to("cuda:0")[0]
            ids2 = torch.cat([ids[0], o1, tail])[None]
            o2 = gen(ids2, a.answer, seed + 1)
            raw = tok.decode(torch.cat([o1, tail, o2]), skip_special_tokens=False)
            n_tok = int(len(o1) + len(o2))
        else:
            raw = tok.decode(o1, skip_special_tokens=False); n_tok = int(len(o1))
        rec = dict(task=r["task"], arm=r["arm"], sample=k, model=a.model, raw=raw, tokens=n_tok, prompt_tokens=int(ids.shape[1]),
                   forced_answer=forced, gen_s=round(time.time() - t0, 1))
        with open(a.out, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(r["task"], r["arm"], k, "tokens", n_tok, "forced", forced, "%.0f s" % rec["gen_s"], flush=True)
print("DONE")
