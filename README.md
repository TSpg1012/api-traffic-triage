# API Traffic Triage Assistant

LLM agent that investigates API gateway logs and recommends a token-bucket
rate-limit policy (r, b, action) per client type: human, good bot, bad bot,
AI agent. Course project, Deep Learning Architectures and Models, 2026.
All data is synthetic (seeded generator). No real personal data.

Status: eval set and baseline done. System (tools, retrieval, agent loop),
ablation, injection tests: in progress.

## Setup
```
git clone https://github.com/TSpg1012/api-traffic-triage
cd api-traffic-triage
python -m venv .venv
source .venv/Scripts/activate      # Windows Git Bash (Linux/Mac: .venv/bin/activate)
pip install requests numpy pandas mcp
ollama pull qwen2.5:3b             # Ollama must be running (port 11434)
```

## What was done, in order
1. Generate synthetic logs (seed 42): `data/logs.csv`, `data/truth.json`
   ```
   python src/generate_logs.py
   ```
2. Token-bucket simulator (starts full, 1 token per request, rejected costs nothing)
   ```
   python src/simulate_bucket.py --selftest
   python src/simulate_bucket.py c36 2 10      # 1248 rejected of 1977
   ```
3. Policy document: `policy.md` (rules per client class, source of truth)
4. Build the eval set. Gold answers come from truth.json, logs and the
   simulator, never from a model. Written BEFORE any model run.
   ```
   python eval/build_eval.py       # 43 items, 15 hard -> eval/data/eval.jsonl
   ```
   Labelling rules: `eval/LABELLING.md`
5. Freeze the eval set (git commit and tag, before running any model)
   ```
   git commit -m "freeze eval set"
   git tag eval-frozen
   ```
   Do not rerun build_eval.py or edit eval.jsonl after this.
6. Baseline: same model (qwen2.5:3b), plain prompt, no logs, no tools, no loop
   ```
   python eval/run_baseline.py
   ```
   Resumable (rerun continues from eval/results/baseline.jsonl).
   Delete that file to start a fresh run.

## Results so far
Baseline: 6/43 = 14.0%, 95% Wilson CI [6.6%, 27.3%]
by kind: classify 4/11, count 0/5, policy 0/5, recommend 0/6,
refuse 1/3, shared_ip 1/2, simulate 0/9, two_requests 0/2.
0 timeouts. Two refusals (q38, q39) were right in substance but lacked the
required `FINAL:` line, so the strict grader marks them wrong.

## Grading
`eval/grader.py` reads only the last `FINAL:` line, lowercases, compares
numbers as numbers, and requires every `;`-separated part to match.

## Still to do
tools + MCP server, retrieval over policy.md, agent loop (max 6 steps),
system run + paired comparison + bootstrap, ablation, 5 injection tests
(2 indirect) before/after defence, REPORT.pdf, recording, peer reviews.