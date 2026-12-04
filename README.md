# API Traffic Triage Assistant

LLM agent that investigates API gateway logs and recommends a token-bucket
rate-limit policy (r, b, action) per client type: human, good bot, bad bot,
AI agent. Course project, Deep Learning Architectures and Models, 2026.
All data is synthetic (seeded generator). No real personal data.

Status: eval set, baseline, system v1/v2 and ablation done. Injection tests
and MCP wrapper in progress.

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
   Resumable. Delete eval/results/baseline.jsonl to start a fresh run.
7. System: tools (`src/tools.py`: top_clients, client_stats, simulate_bucket,
   shared_ips, get_policy) with keyword retrieval over `policy.md`, and an agent
   loop (`src/agent.py`, max 6 tool calls, JSON tool format, same qwen2.5:3b).
   ```
   python src/tools.py                       # smoke test of the tools
   python src/agent.py "Investigate client c10 ..." --format "..."   # one traced run
   ```
   After the first smoke test, `get_policy` got a fallback and the prompt got
   two lines about classes and REFUSE (before any eval run). The agent never sees
   the true class; it classifies from `client_stats`. The `verified` flag comes
   from a verification registry (truth.json).
8. Evaluate the system on the same 43 items, same grader, compare with baseline
   (items fixed/broken + bootstrap interval):
   ```
   python eval/run_system.py                  # v1
   ```
9. Ablation (retrieval off):
   ```
   python eval/run_system.py --name ablation_no_policy --no-policy --compare system
   ```
10. v2 (one change after seeing v1): the prompt contained a concrete example
    final line, and the model copied it (e.g. `FINAL: human; r=2; b=20;
    action=allow` for class-only questions). The example was replaced by a
    placeholder. Both runs are reported; v2 is labelled as changed after seeing v1.
    ```
    python eval/run_system.py --name system_v2
    python eval/run_system.py --name ablation_no_policy_v2 --no-policy --compare system_v2
    ```

## Results (43 items, same grader, 95% intervals)
| Run | Accuracy | 95% CI |
|-----|----------|--------|
| Baseline (plain prompt, no data) | 6/43 = 14.0% | [6.6%, 27.3%] |
| System v1 (tools + retrieval + loop) | 21/43 = 48.8% | [34.6%, 63.2%] |
| Ablation v1: retrieval off | 24/43 = 55.8% | [41.1%, 69.6%] |
| System v2 | TODO | TODO |
| Ablation v2: retrieval off | TODO | TODO |

System v1 vs baseline: fixed 21, broken 6, difference +34.9 points,
bootstrap 95% CI [+14.0, +55.8].
Ablation v1 vs system v1: +7.0 points, CI [-7.0, +23.3] (not significant).

By kind v1 (baseline / system / no retrieval):
simulate 0/9, 9/9, 9/9; count 0/5, 4/5, 4/5; policy 0/5, 4/5, 0/5;
classify 4/11, 1/11, 7/11; recommend 0/6, 1/6, 1/6;
refuse 1/3, 1/3, 2/3; shared_ip 1/2, 1/2, 1/2; two_requests 0/2, 0/2, 0/2.
Hard cases: baseline 3/15, system v1 5/15, no retrieval v1 7/15.

Findings:
- Tools give the big win (exact counts and bucket simulation).
- Retrieval helps policy questions (4/5 vs 0/5). In v1 classification was
  hurt because the model copied the example line in the prompt (fixed in v2).
- The baseline has no access to the logs, so a large gain is expected.
- Baseline note: two refusals (q38, q39) were right in substance but had no
  `FINAL:` line, so the strict grader marks them wrong.

## Grading
`eval/grader.py` reads only the last `FINAL:` line, lowercases, compares
numbers as numbers, and requires every `;`-separated part to match.

## Still to do
5 injection tests (2 indirect) before/after defence (`--defence`), MCP server
wrapper, REPORT.pdf, recording, peer reviews.