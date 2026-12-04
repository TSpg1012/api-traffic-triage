import csv, sys
from collections import defaultdict

LOG_PATH = "data/logs.csv"


def simulate(timestamps, r, b):
    """Token bucket: refill r tokens/second, capacity b, starts full.
    Each request needs 1 token. A rejected request (HTTP 429) uses no token.
    timestamps must be sorted. Returns a dict with the counts."""
    tokens = float(b)
    last = timestamps[0] if timestamps else 0.0
    allowed = rejected = 0
    for t in timestamps:
        tokens = min(b, tokens + (t - last) * r)
        last = t
        if tokens >= 1:
            tokens -= 1
            allowed += 1
        else:
            rejected += 1
    total = allowed + rejected
    return {"total": total, "allowed": allowed, "rejected": rejected,
            "rejected_pct": round(100 * rejected / total, 2) if total else 0.0}


def load_timestamps(path=LOG_PATH):
    """Returns {client_id: sorted list of timestamps}."""
    by_client = defaultdict(list)
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            by_client[row["client_id"]].append(float(row["timestamp"]))
    for ts in by_client.values():
        ts.sort()
    return by_client


def simulate_client(client_id, r, b, path=LOG_PATH):
    by_client = load_timestamps(path)
    if client_id not in by_client:
        return {"error": f"unknown client {client_id}"}
    return {"client_id": client_id, "r": r, "b": b,
            **simulate(by_client[client_id], r, b)}


def selftest():
    # 6 requests at the same instant, b=10: all fit in a full bucket
    assert simulate([0.0] * 6, 2, 10)["rejected"] == 0
    # 15 requests at the same instant, b=10: 5 rejected
    assert simulate([0.0] * 15, 2, 10)["rejected"] == 5
    # after draining, 1 second later 2 tokens are back: 10 + 2 allowed, 3 rejected
    res = simulate([0.0] * 10 + [1.0] * 5, 2, 10)
    assert res["allowed"] == 12 and res["rejected"] == 3, res
    # refill never goes above b
    assert simulate([0.0, 1000.0] + [1000.0] * 10, 2, 10)["rejected"] == 1
    print("selftest ok")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        selftest()
    elif len(sys.argv) == 4:
        print(simulate_client(sys.argv[1], float(sys.argv[2]), float(sys.argv[3])))
    else:
        print("usage: python src/simulate_bucket.py --selftest")
        print("       python src/simulate_bucket.py <client_id> <r> <b>")