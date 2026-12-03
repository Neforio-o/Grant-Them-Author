import os
import re
from collections import Counter
import joblib
import numpy as np
import fasttext

STOP_WORDS = {
    "a", "an", "the", "and", "or", "in", "on", "at", "to", "of",
    "for", "with", "by", "from", "as", "is", "am", "are", "was", "were",
}
_TOKEN_RE = re.compile(r"[a-z0-9']+")


def tokenize(text: str) -> list[str]:
    return [w for w in _TOKEN_RE.findall(text.lower()) if len(w) >= 2 and w not in STOP_WORDS]


def make_ft_vector(tokens: list[str], ft_model, idf_dict: dict, oov_idf: float, dim: int) -> np.ndarray:
    if not tokens:
        return np.zeros(dim, dtype=np.float32)

    acc = np.zeros(dim, dtype=np.float32)
    wsum = 0.0
    for w, tf in Counter(tokens).items():
        wv = ft_model.get_word_vector(w).astype(np.float32)
        wv /= np.linalg.norm(wv) + 1e-12
        weight = (1.0 + np.log(tf)) * idf_dict.get(w, oov_idf)
        acc += wv * weight
        wsum += weight

    if wsum == 0.0:
        return np.zeros(dim, dtype=np.float32)
    acc /= wsum
    return acc / (np.linalg.norm(acc) + 1e-12)


class SongSearchEngine:
    def __init__(self, artifacts_dir: str):
        self.ft = fasttext.load_model(os.path.join(artifacts_dir, "fasttext.bin"))
        data = joblib.load(os.path.join(artifacts_dir, "index.joblib"))

        self.docs = data["doc_vectors"]
        self.tfidf_matrix = data["tfidf_matrix"]
        self.vectorizer = data["vectorizer"]
        self.idf = data["idf_dict"]
        self.dim = data["dim"]
        self.alpha = data["alpha"]
        self.oov_idf = data["oov_idf"]

    def search(self, query: str, top_k: int = 5) -> list[tuple[int, float]]:
        tokens = tokenize(query)
        if not tokens:
            return []

        qv = make_ft_vector(tokens, self.ft, self.idf, self.oov_idf, self.dim)
        ft_scores = self.docs @ qv

        q_tfidf = self.vectorizer.transform([" ".join(tokens)])
        tfidf_scores = (self.tfidf_matrix @ q_tfidf.T).toarray().ravel()

        scores = self.alpha * tfidf_scores + (1.0 - self.alpha) * ft_scores

        top = np.argpartition(-scores, top_k)[:top_k]
        top = top[np.argsort(-scores[top])]
        return [(int(i), float(scores[i])) for i in top]