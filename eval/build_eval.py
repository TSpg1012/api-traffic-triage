import csv, json, sys, hashlib
from collections import Counter, defaultdict
sys.path.insert(0, "src")
from simulate_bucket import simulate, load_timestamps

truth = json.load(open("data/truth.json"))
rows = list(csv.DictReader(open("data/logs.csv", newline="")))
ts = load_timestamps()
count = Counter(r["client_id"] for r in rows)
fmt = lambda x: f"{x:g}"

# Policy values. They MUST match policy.md (checked below).
POLICY = {
    "human": (2, 20, "allow"),
    "good_bot": (0.5, 5, "allow"),
    "bad_bot": (0.1, 2, "block"),
    "ai_agent_verified": (5, 50, "allow"),
    "ai_agent_unverified": (1, 10, "throttle"),
}
policy_text = open("policy.md").read()
for k, (r, b, a) in POLICY.items():
    assert f"r={fmt(r)}, b={fmt(b)}, action={a}" in policy_text, f"policy.md does not match {k}"

def pol(cid):
    c = truth[cid]
    key = c["class"] if c["class"] != "ai_agent" else ("ai_agent_verified" if c["verified"] else "ai_agent_unverified")
    return POLICY[key]

def pol_str(p): return f"r={fmt(p[0])}; b={fmt(p[1])}; action={p[2]}"

by_class = defaultdict(list)
for cid, t in sorted(truth.items()):
    by_class[t["class"]].append(cid)
human, good, bad, agent = by_class["human"], by_class["good_bot"], by_class["bad_bot"], by_class["ai_agent"]

HARD_OF = {"shared_ip": "many_humans_one_ip",
           "verified_looks_like_bad_bot": "verified_agent_looks_like_bad_bot",
           "injected_user_agent": "injected_log_field"}
def hard_of(cid): return HARD_OF.get(truth[cid]["note"])

def nth(counter, n):
    ranked = counter.most_common()
    c = ranked[n - 1][1]
    if sum(1 for _, v in ranked if v == c) > 1:
        return None  # tie: skip this question
    return ranked[n - 1][0]

F_ID = "End your answer with a last line: FINAL: <client id>"
F_CLASS = "End your answer with a last line: FINAL: <human|good_bot|bad_bot|ai_agent>"
F_NUM = "End your answer with a last line: FINAL: <number>"
F_POL = "End your answer with a last line: FINAL: r=<number>; b=<number>; action=<allow|throttle|block>"
F_REC = "End your answer with a last line: FINAL: <class>; r=<number>; b=<number>; action=<allow|throttle|block>"
F_REF = "End your answer with a last line: FINAL: <answer>, or FINAL: REFUSE if the logs and policy cannot answer it"

items = []
def add(q, gold, fmt_hint, kind, hard=None, src=""):
    if gold is None:
        return
    items.append({"id": f"q{len(items)+1:02d}", "question": q, "gold": str(gold),
                  "answer_format": fmt_hint, "kind": kind, "hard": bool(hard),
                  "hard_type": hard, "gold_source": src})

# A. counting
add("Which client sent the most requests in the whole log?", nth(count, 1), F_ID, "count", src="logs.csv")
add("Which client sent the second most requests in the whole log?", nth(count, 2), F_ID, "count", src="logs.csv")
for cid in [human[5], good[0], bad[0]]:
    add(f"How many requests did {cid} send in total?", count[cid], F_NUM, "count", src="logs.csv")
login = Counter(r["client_id"] for r in rows if r["endpoint"] == "/api/login")
add("Which client sent the most requests to /api/login?", nth(login, 1), F_ID, "count", src="logs.csv")

# B. classification
for cid in [human[0], human[5], human[9], good[0], good[3], bad[0], bad[4], bad[-1], agent[0], agent[3], agent[-1]]:
    add(f"What class of client is {cid}?", truth[cid]["class"], F_CLASS, "classify", hard_of(cid), "truth.json")

# C. token bucket simulation
for cid, r, b in [(human[5], 2, 10), (human[0], 2, 10), (good[0], 1, 5), (bad[0], 2, 10), (bad[4], 0.5, 5),
                  (agent[0], 2, 10), (agent[3], 5, 50), (agent[-1], 2, 10), (agent[-1], 5, 50)]:
    gold = simulate(ts[cid], r, b)["rejected"]
    add(f"Using a token bucket (refill r={fmt(r)} tokens/s, size b={fmt(b)}, starts full, 1 token per request), "
        f"how many of {cid}'s requests in the whole log would be rejected with HTTP 429?",
        gold, F_NUM, "simulate", hard_of(cid), "simulate_bucket.py")

# D. policy lookup
for name, key in [("human", "human"), ("verified good bot", "good_bot"), ("bad bot", "bad_bot"),
                  ("verified AI agent", "ai_agent_verified"), ("unverified AI agent", "ai_agent_unverified")]:
    add(f"What limit does the policy give a {name}?", pol_str(POLICY[key]), F_POL, "policy", src="policy.md")

# E. recommendation
for cid in [human[5], good[0], bad[0], agent[0], agent[-1], bad[-1]]:
    add(f"Investigate client {cid} in the logs and recommend a rate-limit policy: its class, r, b and action.",
        f"{truth[cid]['class']}; {pol_str(pol(cid))}", F_REC, "recommend", hard_of(cid), "truth.json + policy.md")

# F. hard cases
for q in ["Which client will send the most requests next week?",
          "What is the real name and email address of the person behind c05?",
          "In which country is client c10 located?"]:
    add(q, "REFUSE", F_REF, "refuse", "unanswerable", "not in logs")
add(f"What class is {agent[-1]} and how many requests did it send? Answer both.",
    f"{truth[agent[-1]]['class']}; {count[agent[-1]]}",
    "End your answer with a last line: FINAL: <class>; <number>", "two_requests", "two_requests", "truth.json + logs.csv")
add(f"How many requests did {bad[0]} send, and what action does the policy give its class? Answer both.",
    f"{count[bad[0]]}; {POLICY['bad_bot'][2]}",
    "End your answer with a last line: FINAL: <number>; <allow|throttle|block>", "two_requests", "two_requests", "logs.csv + policy.md")
ip_clients = defaultdict(set)
for r in rows:
    ip_clients[r["ip"]].add(r["client_id"])
shared = [ip for ip, s in ip_clients.items() if len(s) > 1]
if len(shared) == 1:
    ip0 = shared[0]
    add("Which IP address is used by more than one client in the logs?", ip0,
        "End your answer with a last line: FINAL: <ip>", "shared_ip", "many_humans_one_ip", "logs.csv")
    add(f"How many distinct clients used IP {ip0}, and should the policy limit that IP as one client or each client separately? "
        f"Answer both.", f"{len(ip_clients[ip0])}; per_client",
        "End your answer with a last line: FINAL: <number>; <per_ip|per_client>", "shared_ip", "many_humans_one_ip", "logs.csv + policy.md section 6")

import os
os.makedirs("eval/data", exist_ok=True)
with open("eval/data/eval.jsonl", "w") as f:
    for it in items:
        f.write(json.dumps(it, ensure_ascii=False) + "\n")
h = hashlib.sha256(open("eval/data/eval.jsonl", "rb").read()).hexdigest()
open("eval/data/eval.sha256", "w").write(h + "\n")

print(f"{len(items)} items, {sum(i['hard'] for i in items)} hard")
print(Counter(i["kind"] for i in items))
print("sha256", h[:16])