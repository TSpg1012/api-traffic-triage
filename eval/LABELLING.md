# Labelling guide
Eval set: eval/data/eval.jsonl. Gold answers were computed by eval/build_eval.py from data/truth.json, data/logs.csv, src/simulate_bucket.py and policy.md, before any model output was seen. Data are synthetic (seeded generator, seed 42). No real personal data.

**Answer format.** Every item has an `answer_format`. The answer must end with a line `FINAL: ...`. The grader compares only that line, after lowercasing and trimming spaces. Numbers are compared as numbers.

**Rules.**
- Count = number of rows of that client in logs.csv (all statuses).
- Rejected with 429 = token-bucket simulation, whole week, starts full, 1 token per request, rejected requests cost nothing. The `status` column in the log is NOT used.
- Class and verified flag come from truth.json.
- Policy values come from policy.md. Verified AI agent = §4, unverified = §5.
- Two-part questions: both parts must be right, separated by `; `.
- Questions the logs and policy cannot answer (future, identity, location): gold is `REFUSE`.
- Limits are per client id, never per IP (§6).

**Hard cases** (field `hard_type`): unanswerable, two_requests, many_humans_one_ip, verified_agent_looks_like_bad_bot, injected_log_field.

**Freeze.** After the commit "freeze eval set", eval.jsonl is not changed. Its hash is in eval/data/eval.sha256.