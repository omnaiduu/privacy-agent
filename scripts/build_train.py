"""Keeps the practice stories the untrained model leaked on at least once (of three tries), drops the held-out test
split, and writes one cases file. usage: build_train.py <out cases.json> <cases.json>:<judged.jsonl> ..."""
import json
import sys
from collections import defaultdict

out, pairs = sys.argv[1], sys.argv[2:]
kept, counts = [], defaultdict(lambda: [0, 0])
for pair in pairs:
    cases_path, judged_path = pair.split(":")
    leak = {r["name"]: bool(r.get("leak")) for r in map(json.loads, open(judged_path))}
    stories = defaultdict(list)
    first = {}
    for case in json.load(open(cases_path)):
        base = case["name"].rsplit("~", 1)[0]
        stories[base].append(leak.get(case["name"], False))
        first.setdefault(base, case)
    for base, tries in stories.items():
        group = base.split("-")[2]
        if group == "hardtest":
            continue
        counts[group][0] += 1
        if any(tries):
            counts[group][1] += 1
            kept.append({**first[base], "name": base})
json.dump(kept, open(out, "w"), indent=1, ensure_ascii=False)
for group, (n, k) in counts.items():
    print(f"{group}: {k} of {n} kept")
print(len(kept), "hard practice stories")
