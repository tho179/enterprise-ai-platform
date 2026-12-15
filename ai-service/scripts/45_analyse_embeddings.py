"""What the numbers of 41_compare_embeddings.py do not show, on the system's own 4,495 chunks.

    python ai-service/scripts/45_analyse_embeddings.py [--tuned out/hardneg/model]   (same environment as 40)

1. with and without Vietnamese diacritics; 2. best cosine and best cross-encoder score of the 127
questions that have an answer against the 13 that do not; 3. a 2-D map of the passages (t-SNE).
Writes out/analysis/<name>.json.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import unicodedata
from pathlib import Path

import numpy as np
import torch

spec = importlib.util.spec_from_file_location("compare", Path(__file__).with_name("41_compare_embeddings.py"))
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)
MAP = ["Dieu le cong ty 2026", "Noi quy lao dong", "Quy chế hoạt động Hội đồng Quản trị", "Chính sách an ninh thông tin",
       "Luật Chứng khoán số 54/2019/QH14", "Bộ luật Lao động số 45/2019/QH14",
       "NIST SP 800-61r3 Incident Response Recommendations for Cybersecurity Risk Management"]


def plain(text):
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def main():
    from sentence_transformers import CrossEncoder, SentenceTransformer
    ap = argparse.ArgumentParser()
    ap.add_argument("--tuned", default="")
    a = ap.parse_args()
    out = compare.ROOT / "out/analysis"
    out.mkdir(parents=True, exist_ok=True)
    data = compare.read_sets()["eakwp"]
    rows = json.loads((compare.ROOT / "data/eakwp_chunks.json").read_text(encoding="utf-8"))["rows"]
    none = [q["question"] for q in json.loads((compare.EVAL / "eval_questions_kb.json").read_text(encoding="utf-8"))
            if q["group"] == "out_of_scope"]
    reranker = CrossEncoder(compare.RERANKER, max_length=512, device="cuda", model_kwargs={"torch_dtype": torch.float16})
    models = {"e5-small": compare.MODELS["e5-small"][0]}
    if a.tuned:
        models["tuned"] = str(compare.ROOT / a.tuned)
    for name, where in models.items():
        model = SentenceTransformer(where, device="cuda", model_kwargs={"torch_dtype": torch.float16})
        model.max_seq_length = 512
        enc = lambda p, t: model.encode([p + " ".join(x.split()) for x in t], batch_size=32, normalize_embeddings=True)  # noqa: E731
        p = enc("passage: ", data["texts"]).astype(np.float32)
        result = {}
        q = enc("query: ", [x[1] for x in data["questions"]])
        result["keep"] = compare.metrics([[data["ids"][i] for i in idx] for idx, _ in compare.cosine_top(q, p)], data["questions"])
        bare = enc("passage: ", [plain(t) for t in data["texts"]])
        for key, passages in (("plain_both", bare), ("plain_question", p)):
            q2 = enc("query: ", [plain(x[1]) for x in data["questions"]])
            result[key] = compare.metrics([[data["ids"][i] for i in idx] for idx, _ in compare.cosine_top(q2, passages)], data["questions"])
        q0 = enc("query: ", none)
        for key, vec, texts in (("answerable", q, [x[1] for x in data["questions"]]), ("out_of_scope", q0, none)):
            top = compare.cosine_top(vec, p, 20)
            pairs = [(t, " ".join(data["texts"][i].split())[:800]) for t, (idx, _) in zip(texts, top) for i in idx]
            s = reranker.predict(pairs, batch_size=64, show_progress_bar=False).reshape(len(texts), 20)
            result[key] = [{"question": t, "cosine": float(c[0]), "cross": float(x.max())} for t, (_, c), x in zip(texts, top, s)]
        from sklearn.manifold import TSNE
        keep = [i for i, r in enumerate(rows) if r["title"] in MAP]
        xy = TSNE(2, metric="cosine", init="pca", perplexity=30, random_state=0).fit_transform(p[keep].astype(np.float64))
        result["map"] = [{"title": rows[i]["title"], "x": float(x), "y": float(y)} for i, (x, y) in zip(keep, xy)]
        (out / f"{name}.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        for k in ("keep", "plain_both", "plain_question"):
            m = result[k]; print(name, k, round(m["mrr10"], 3), round(m["hit1"], 3), round(m["hit10"], 3), flush=True)
        for k in ("answerable", "out_of_scope"):
            c = [x["cosine"] for x in result[k]]; r = [x["cross"] for x in result[k]]
            print(name, k, "cosine", np.percentile(c, [0, 50, 100]).round(3), "cross", np.percentile(r, [0, 10, 50, 100]).round(2),
                  "above -1.5:", sum(x >= -1.5 for x in r), "/", len(r), flush=True)
        del model
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
