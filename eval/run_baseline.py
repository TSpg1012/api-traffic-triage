import json, math, os, sys, requests
sys.path.insert(0, "eval")
from grader import grade

MODEL = "qwen2.5:3b"
items = [json.loads(l) for l in open("eval/data/eval.jsonl")]
PATH = "eval/results/baseline.jsonl"

def ask(q):
    try:
        r = requests.post("http://localhost:11434/api/chat", json={
            "model": MODEL, "stream": False,
            "options": {"temperature": 0, "seed": 42, "num_predict": 400},
            "messages": [{"role": "user", "content": q}]}, timeout=180)
        return r.json()["message"]["content"]
    except requests.exceptions.Timeout:
        return "TIMEOUT"

def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

os.makedirs("eval/results", exist_ok=True)
done = {}
if os.path.exists(PATH):
    for l in open(PATH):
        o = json.loads(l)
        done[o["id"]] = o

out = []
with open(PATH, "a") as f:
    for it in items:
        if it["id"] in done:
            o = done[it["id"]]
        else:
            ans = ask(f"{it['question']}\n{it['answer_format']}")
            o = {"id": it["id"], "correct": grade(ans, it["gold"]), "output": ans}
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
            f.flush()
        out.append(o)
        print(o["id"], "OK" if o["correct"] else "--", flush=True)

correct = [o["correct"] for o in out]
k, n = sum(correct), len(correct)
lo, hi = wilson(k, n)
print(f"\nBaseline accuracy: {k}/{n} = {k/n:.1%}  95% CI [{lo:.1%}, {hi:.1%}]")
for kind in sorted({i['kind'] for i in items}):
    ks = [o["correct"] for o, i in zip(out, items) if i["kind"] == kind]
    print(f"  {kind}: {sum(ks)}/{len(ks)}")