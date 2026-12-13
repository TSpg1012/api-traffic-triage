import json

rows = [json.loads(l) for l in open("eval/results/system_v2.jsonl", encoding="utf-8")]
print("keys:", list(rows[0].keys()))
print("rows:", len(rows))
print()
for r in rows:
    if r.get("id") in ["q31", "q32", "q33", "q34", "q35", "q36"]:
        print(r.get("id"))
        for k, v in r.items():
            if k != "id":
                print("  ", k, "=>", str(v)[-300:])
        print()