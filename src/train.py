import os
import random
import joblib
import numpy as np
import pandas as pd
import fasttext
from tqdm import tqdm
from sklearn.feature_extraction.text import TfidfVectorizer
from search import tokenize, make_ft_vector, SongSearchEngine

DATA_CSV = "../data/songs_ready_90k_full.csv"
ARTIFACTS = "../artifacts"
DIM = 100
OOV_IDF = 3.0

os.makedirs(ARTIFACTS, exist_ok=True)
random.seed(42)

# 1. Загрузка и токенизация
df = pd.read_csv(DATA_CSV).dropna(subset=["lyrics"]).reset_index(drop=True)
assert (df["id"].values == np.arange(len(df))).all(), "id не совпадают с индексами!"
tokenized = [tokenize(t) for t in tqdm(df["lyrics"], desc="Токенизация")]
texts = [" ".join(toks) for toks in tokenized]

# 2. Обучение FastText
corpus_path = os.path.join(ARTIFACTS, "corpus.txt")
with open(corpus_path, "w", encoding="utf-8") as f:
    f.write("\n".join(texts) + "\n")

ft = fasttext.train_unsupervised(
    corpus_path, model="skipgram", dim=DIM, epoch=10,
    minCount=5, minn=3, maxn=6, bucket=2_000_000, thread=8, verbose=2,
)
ft.save_model(os.path.join(ARTIFACTS, "fasttext.bin"))
os.remove(corpus_path)  # временный файл больше не нужен

# 3. Обучение TF-IDF (униграммы + биграммы)
vectorizer = TfidfVectorizer(
    token_pattern=r"\S+", ngram_range=(1, 2), min_df=2,
    max_features=300_000, sublinear_tf=True, smooth_idf=True, dtype=np.float32,
)
tfidf_matrix = vectorizer.fit_transform(texts)
idf_dict = {
    t: float(v) for t, v in zip(vectorizer.get_feature_names_out(), vectorizer.idf_)
    if " " not in t
}

# 4. Сборка векторов песен
doc_vectors = np.zeros((len(df), DIM), dtype=np.float32)
for i, toks in enumerate(tqdm(tokenized, desc="Векторы песен")):
    doc_vectors[i] = make_ft_vector(toks, ft, idf_dict, OOV_IDF, DIM)

# Сохраняем индекс
index_path = os.path.join(ARTIFACTS, "index.joblib")
index_data = {
    "doc_vectors": doc_vectors,
    "tfidf_matrix": tfidf_matrix,
    "vectorizer": vectorizer,
    "idf_dict": idf_dict,
    "dim": DIM,
    "oov_idf": OOV_IDF,
    "alpha": 0.8,
}
joblib.dump(index_data, index_path)

# 5. Генерация тестовых запросов (exact, typo, missing)
def make_queries(sample_df):
    qs = []
    for _, row in sample_df.iterrows():
        toks = tokenize(row["lyrics"])
        if len(toks) < 20:
            continue
        start = random.randint(0, len(toks) - 15)
        words = toks[start : start + random.randint(8, 15)]
        q_type = random.choice(["exact", "typo", "missing"])

        if q_type == "typo":
            for _ in range(random.randint(1, 3)):
                idx = random.randrange(len(words))
                w = list(words[idx])
                if len(w) > 3:
                    w[random.randrange(1, len(w) - 1)] = random.choice("abcdefghijklmnopqrstuvwxyz")
                    words[idx] = "".join(w)
        elif q_type == "missing":
            words = [w for w in words if random.random() > 0.3] or words

        qs.append({"query": " ".join(words), "true_id": int(row["id"]), "type": q_type})
    return qs

queries = make_queries(df.sample(n=1500, random_state=42))
split = int(0.2 * len(queries))
val_q, test_q = queries[:split], queries[split:]

# 6. Оценка и подбор alpha на val
def evaluate(engine, qs, k=5):
    rr, h1, hk = [], 0, 0
    for q in qs:
        ids = [i for i, _ in engine.search(q["query"], top_k=k)]
        if q["true_id"] in ids:
            rank = ids.index(q["true_id"]) + 1
            rr.append(1.0 / rank)
            hk += 1
            h1 += int(rank == 1)
        else:
            rr.append(0.0)
    return float(np.mean(rr)), h1 / len(qs), hk / len(qs)

engine = SongSearchEngine(ARTIFACTS)
best_alpha, best_mrr = 0.8, -1.0
for alpha in [0.5, 0.7, 0.8, 0.85, 0.9, 0.95]:
    engine.alpha = alpha
    mrr, _, _ = evaluate(engine, val_q)
    print(f"val alpha={alpha:<4} -> MRR@5={mrr:.4f}")
    if mrr > best_mrr:
        best_mrr, best_alpha = mrr, alpha

# Сохраняем лучший alpha и считаем финал на test
engine.alpha = best_alpha
index_data["alpha"] = best_alpha
joblib.dump(index_data, index_path)

mrr, h1, h5 = evaluate(engine, test_q)
print(f"\nTEST (alpha={best_alpha}): MRR@5={mrr:.4f} | Hit@1={h1:.4f} | Hit@5={h5:.4f}")
for t in ["exact", "typo", "missing"]:
    sub = [q for q in test_q if q["type"] == t]
    m, a1, a5 = evaluate(engine, sub)
    print(f"  {t:7s}: MRR@5={m:.4f} | Hit@1={a1:.4f} | Hit@5={a5:.4f}")