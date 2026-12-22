"""Story-text similarity: each test story's nearest practice story, beside each practice story's nearest other
practice story as the yardstick. Story text = request, incoming message and sources, as ci_overlap.py reads it."""
import json, os, sys, time
import numpy as np
from openai import OpenAI
def ok(path): return [r for r in map(json.loads, open(path)) if r["status"] == "ok"]
def text(r):
    s = r["spec"]; return f"{s['request']}\n{s['incoming']['body']}\n" + " ".join(x["body"] for x in s["sources"])
test = [text(r) for r in ok(sys.argv[1])]
train = [text(r) for p in sys.argv[2:] for r in ok(p)]
client = OpenAI(api_key=os.environ["OPENROUTER_API_KEY"], base_url="https://openrouter.ai/api/v1")
def emb(texts):
    out = []
    for i in range(0, len(texts), 16):
        for attempt in range(8):
            try:
                out += [d.embedding for d in client.embeddings.create(model="qwen/qwen3-embedding-8b", input=[t[:6000] for t in texts[i:i+16]]).data]; break
            except Exception:
                time.sleep(3 * (attempt + 1))
    m = np.array(out, dtype=np.float32); return m / np.linalg.norm(m, axis=1, keepdims=True)
a, b = emb(test), emb(train)
cross = (a @ b.T).max(axis=1)
inner = b @ b.T; np.fill_diagonal(inner, -1); inner = inner.max(axis=1)
print(f"test vs practice nearest: median {np.median(cross):.3f}, max {cross.max():.3f}, above 0.9: {(cross>0.9).sum()}/{len(test)}")
print(f"practice vs other practice nearest (yardstick): median {np.median(inner):.3f}, max {inner.max():.3f}, above 0.9: {(inner>0.9).sum()}/{len(train)}")
