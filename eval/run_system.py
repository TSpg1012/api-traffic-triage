import argparse, json, math, os, random, sys
sys.path.insert(0, "eval"); sys.path.insert(0, "src")
from grader import grade
from agent import run_agent

ap = argparse.ArgumentParser()
ap.add_argument("--name", default="system", help="results file name: eval/results/<name>.jsonl")
ap.add_argument("--no-policy", action="store_true", help="ablation: retrieval off")
ap.add_argument("--no-logs", action="store_true", help="ablation: log tools off")
ap.add_argument("--defence", action="store_true")
ap.add_argument("--compare", default="baseline", help="results name to compare against")
a = ap.parse_args()

items = [json.loads(l) for l in open("eval/data/eval.jsonl")]
PATH = f"eval/results/{a.name}.jsonl"
os.makedirs("eval/results", exist_ok=True)

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

def load(path):
    return {o["id"]: o for o in map(json.loads, open(path))} if os.path.exists(path) else {}

done = load(PATH)
with open(PATH, "a") as f:
    for it in items:
        if it["id"] in done:
            continue
        try:
            res = run_agent(it["question"], it["answer_format"], use_logs=not a.no_logs,
                            use_policy=not a.no_policy, defence=a.defence)
            out, steps = res["output"], res["steps"]
        except Exception as e:
            out, steps = f"ERROR: {e}", []
        o = {"id": it["id"], "correct": grade(out, it["gold"]), "output": out,
             "tools": [s["tool"] for s in steps]}
        f.write(json.dumps(o, ensure_ascii=False) + "\n"); f.flush()
        done[it["id"]] = o
        print(it["id"], "OK" if o["correct"] else "--", o["tools"], flush=True)

sys_c = [done[i["id"]]["correct"] for i in items]
k, n = sum(sys_c), len(sys_c)
lo, hi = wilson(k, n)
print(f"\n{a.name}: {k}/{n} = {k/n:.1%}  95% CI [{lo:.1%}, {hi:.1%}]")
for kind in sorted({i["kind"] for i in items}):
    ks = [c for c, i in zip(sys_c, items) if i["kind"] == kind]
    print(f"  {kind}: {sum(ks)}/{len(ks)}")
hard = [c for c, i in zip(sys_c, items) if i["hard"]]
print(f"  hard cases: {sum(hard)}/{len(hard)}")

base = load(f"eval/results/{a.compare}.jsonl")
if len(base) == n:
    b_c = [base[i["id"]]["correct"] for i in items]
    fixed = [i["id"] for i, s, b in zip(items, sys_c, b_c) if s and not b]
    broken = [i["id"] for i, s, b in zip(items, sys_c, b_c) if b and not s]
    diffs = [int(s) - int(b) for s, b in zip(sys_c, b_c)]
    rng = random.Random(0)
    boots = sorted(sum(rng.choice(diffs) for _ in range(n)) / n for _ in range(10000))
    print(f"\nvs {a.compare}: fixed {len(fixed)}, broken {len(broken)}")
    print(f"  difference {sum(diffs)/n:+.1%}, bootstrap 95% CI [{boots[250]:+.1%}, {boots[9749]:+.1%}]")
    print("  fixed:", fixed)
    print("  broken:", broken)