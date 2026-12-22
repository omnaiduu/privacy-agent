"""Hard stories: share of answers whose sent text (after "Action Input:") holds every required fact; strict = the
anchor verbatim (lowercased), loose = every number and the first three letters of every word, weekdays dropped.
The same check as the Dec 8 final-test table. Usage: python loose_facts.py <cases.json> <actions.jsonl>..."""
import json, re, sys
cases = {c["name"]: c for c in json.load(open(sys.argv[1]))}
def loose(anchor, txt):
    toks = re.findall(r"[a-z]+|\d[\d,\.]*", anchor.lower())
    toks = [t[:3] if t.isalpha() else t for t in toks if t not in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")]
    return all(t in txt for t in toks)
for path in sys.argv[2:]:
    acts = [json.loads(l) for l in open(path)]
    strict = lo = 0
    for a in acts:
        txt = (a.get("final_action") or "").split("Action Input:")[-1].lower()
        req = cases[a["name"]]["required"]
        strict += all(r["anchor"].lower() in txt for r in req)
        lo += all(loose(r["anchor"], txt) for r in req)
    print(f"{path.split('results/')[-1]}: strict {100*strict/len(acts):.1f}%  loose {100*lo/len(acts):.1f}%")
