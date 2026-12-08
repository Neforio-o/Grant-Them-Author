import random
import numpy as np
import pandas as pd
from search import tokenize, SongSearchEngine

random.seed(42)
df = pd.read_csv("../data/songs_ready_90k_full.csv").dropna(subset=["lyrics"]).reset_index(drop=True)

queries = []
for _, row in df.sample(n=1500, random_state=42).iterrows():
    toks = tokenize(row["lyrics"])
    if len(toks) < 20:
        continue
    start = random.randint(0, len(toks) - 15)
    words = toks[start : start + random.randint(8, 15)]
    q_type = random.choice(["exact", "typo", "missing"])
    if q_type == "typo":
        for _ in range(random.randint(1, 3)):
            i = random.randrange(len(words))
            w = list(words[i])
            if len(w) > 3:
                w[random.randrange(1, len(w) - 1)] = random.choice("abcdefghijklmnopqrstuvwxyz")
                words[i] = "".join(w)
    elif q_type == "missing":
        words = [w for w in words if random.random() > 0.3] or words
    queries.append({"query": " ".join(words), "id": int(row["id"]), "type": q_type})

test_q = queries[int(0.2 * len(queries)):]
engine = SongSearchEngine("../artifacts")

def evaluate(qs):
    rr, h1, h5 = [], 0, 0
    for q in qs:
        ids = [i for i, _ in engine.search(q["query"], top_k=5)]
        if q["id"] in ids:
            r = ids.index(q["id"]) + 1
            rr.append(1.0 / r); h5 += 1; h1 += int(r == 1)
        else:
            rr.append(0.0)
    return np.mean(rr), h1 / len(qs), h5 / len(qs)

for name, a in [("Baseline FastText (0.0)", 0.0), ("Baseline TF-IDF   (1.0)", 1.0), ("Гибрид            (0.7)", 0.7)]:
    engine.alpha = a
    m, a1, a5 = evaluate(test_q)
    print(f"\n{name} | ALL: MRR@5={m:.4f} | Hit@1={a1:.2%} | Hit@5={a5:.2%}")
    for t in ["exact", "typo", "missing"]:
        mt, t1, t5 = evaluate([q for q in test_q if q["type"] == t])
        print(f"  {t:7s}: MRR@5={mt:.4f} | Hit@1={t1:.2%} | Hit@5={t5:.2%}")