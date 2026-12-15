"""Compare retrieval models on two labelled sets, the same way for every model.

    python ai-service/scripts/41_compare_embeddings.py [--models bm25,e5-small,...]

- zalo:  788 test questions over their gold articles and 10,000 others drawn at random (public
         legal set, GreenNode copy, MIT); the same pool for every model
- zalo_full: the same questions over all 61,425 articles, for the models of --full only
- eakwp: the questions with gold chunks (eval_questions_kb.json: 87, eval_questions_tabs.json: 40)
         over the 4,495 chunks the system may cite (export of Neo4j, data/eakwp_chunks.json)
Each model is used as its card says: E5 with query/passage prefixes, BKAI on word-segmented text.
Then the cross-encoder of the system reorders the first 20 results.
Writes out/compare/<model>.json (metrics, per-question ranks, 100 first ids).
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import random
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(os.getenv("EAKWP_ML_DIR", "C:/eakwp_ml"))
EVAL = Path(__file__).resolve().parent.parent / "data/eval"
MODELS = {
    "bm25": None,
    "minilm": ("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", "", "", 128),
    "bkai": ("bkai-foundation-models/vietnamese-bi-encoder", "", "", 256),
    "e5-small": ("intfloat/multilingual-e5-small", "query: ", "passage: ", 512),
    "e5-base": ("intfloat/multilingual-e5-base", "query: ", "passage: ", 512),
    "bge-m3": ("BAAI/bge-m3", "", "", 512),
}
RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
DEPTH = 100


def lines(path):
    return [json.loads(x) for x in Path(path).open(encoding="utf-8")]


def read_sets():
    corpus = lines(ROOT / "data/corpus.jsonl")
    questions = {q["_id"]: q["text"] for q in lines(ROOT / "data/queries.jsonl")}
    gold: dict[str, set] = {}
    for r in lines(ROOT / "data/qrels_test.jsonl"):
        gold.setdefault(r["query-id"], set()).add(r["corpus-id"])
    asked_zalo = [(q, questions[q], gold[q], "zalo") for q in gold]
    answers = set().union(*gold.values())
    pool = answers | set(random.Random(1).sample(sorted(c["_id"] for c in corpus if c["_id"] not in answers), 10000))
    sets = {}
    for key, kept in (("zalo", [c for c in corpus if c["_id"] in pool]), ("zalo_full", corpus)):
        sets[key] = {"ids": [c["_id"] for c in kept], "texts": [f"{c['title']}\n{c['text']}" for c in kept],
                     "questions": asked_zalo}
    rows = json.loads((ROOT / "data/eakwp_chunks.json").read_text(encoding="utf-8"))["rows"]
    asked = []
    for name in ("eval_questions_kb.json", "eval_questions_tabs.json"):
        for q in json.loads((EVAL / name).read_text(encoding="utf-8")):
            if q.get("gold_chunk_ids"):
                asked.append((q["id"], q["question"], set(q["gold_chunk_ids"]), q["group"]))
    sets["eakwp"] = {"ids": [r["id"] for r in rows], "texts": [r["text"] for r in rows], "questions": asked}
    return sets


def rank_of(order_ids, gold):
    return next((i for i, x in enumerate(order_ids, 1) if x in gold), 0)


def metrics(tops, questions):
    ranks = [rank_of(t, g) for t, (_, _, g, _) in zip(tops, questions)]
    ndcg = []
    for t, (_, _, g, _) in zip(tops, questions):
        dcg = sum(1 / np.log2(i + 1) for i, x in enumerate(t[:10], 1) if x in g)
        ndcg.append(dcg / sum(1 / np.log2(i + 1) for i in range(1, min(len(g), 10) + 1)))
    rr = np.array([1 / r if 0 < r <= 10 else 0 for r in ranks])
    boot = np.random.default_rng(0).choice(rr, (2000, len(rr))).mean(1)
    return {"n": len(ranks), "mrr10": float(rr.mean()), "mrr10_ci": [float(x) for x in np.percentile(boot, [2.5, 97.5])],
            "ndcg10": float(np.mean(ndcg)),
            **{f"hit{k}": float(np.mean([0 < r <= k for r in ranks])) for k in (1, 3, 5, 10, 20, 50, 100)},
            "ranks": ranks}


def cosine_top(q, p, depth=DEPTH):
    p, out = torch.tensor(p).cuda().float(), []          # 32 bits: in 16 bits close cosines become ties
    for i in range(0, len(q), 64):
        score, idx = (torch.tensor(q[i: i + 64]).cuda().float() @ p.T).topk(min(depth, len(p)), dim=1)
        out += list(zip(idx.cpu().tolist(), score.cpu().tolist()))
    return out


def run_bm25(data):
    import bm25s
    import re
    split = lambda t: re.findall(r"\w+", t.lower())                                           # noqa: E731
    index = bm25s.BM25(k1=1.2, b=0.75)
    started = time.time()
    index.index([split(t) for t in data["texts"]], show_progress=False)
    built = time.time() - started
    found, score, took = [], [], []
    for _, q, _, _ in data["questions"]:
        t0 = time.time()
        idx, s = index.retrieve([split(q)], k=DEPTH, show_progress=False)
        took.append((time.time() - t0) * 1000)
        found.append((idx[0].tolist(), s[0].tolist()))
    return found, {"index_seconds": built, "ms_query_cpu": float(np.median(took))}


def run_dense(name, spec, data, model, prepare):
    _, qp, pp, _ = spec
    started = time.time()
    batch = 16 if name == "bge-m3" else 32
    p = model.encode([pp + prepare(t) for t in data["texts"]], batch_size=batch, normalize_embeddings=True, show_progress_bar=False)
    built = time.time() - started
    q = model.encode([qp + prepare(x[1]) for x in data["questions"]], batch_size=batch, normalize_embeddings=True, show_progress_bar=False)
    return cosine_top(q, p), {"index_seconds_gpu": built, "passages_per_second_gpu": len(p) / built, "dimensions": int(p.shape[1])}


def cpu_ms(spec, questions, prepare):
    """Time to turn one question into a vector on the CPU, as the system does."""
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(spec[0], device="cpu")
    took = []
    for i, x in enumerate(questions[:55]):
        t0 = time.time()
        model.encode(spec[1] + prepare(x[1]), normalize_embeddings=True, show_progress_bar=False)
        if i >= 5:
            took.append((time.time() - t0) * 1000)
    return float(np.median(took))


def rerank(reranker, data, tops, depth=20):
    where = {x: i for i, x in enumerate(data["ids"])}
    pairs = [(q[1], " ".join(data["texts"][where[x]].split())[:800]) for q, t in zip(data["questions"], tops) for x in t[:depth]]
    scores = reranker.predict(pairs, batch_size=64, show_progress_bar=False)
    out, kept, k = [], [], 0
    for t in tops:
        n = len(t[:depth]); s = scores[k: k + n]; k += n
        order = np.argsort(-s)
        out.append([t[i] for i in order] + t[depth:]); kept.append([float(s[i]) for i in order])
    return out, kept


def main():
    from sentence_transformers import CrossEncoder, SentenceTransformer
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--tuned", default="", help="name=folder of a fine-tuned E5, for example e5-small-zalo=out/hardneg/model")
    ap.add_argument("--full", default="bm25,e5-small,tuned", help="models also measured on all articles")
    ap.add_argument("--out", default="compare")
    a = ap.parse_args()
    out = ROOT / "out" / a.out
    out.mkdir(parents=True, exist_ok=True)
    wanted = [m for m in a.models.split(",") if m]
    for item in filter(None, a.tuned.split(",")):
        name, folder = item.split("=")
        MODELS[name] = (str(ROOT / folder), "query: ", "passage: ", 512)
        wanted.append(name)
    sets = read_sets()
    reranker = CrossEncoder(RERANKER, max_length=512, device="cuda", model_kwargs={"torch_dtype": torch.float16})
    for name in wanted:
        spec, result = MODELS[name], {"model": name}
        prepare = lambda t: " ".join(t.split())                                               # noqa: E731
        if name == "bkai":
            from pyvi import ViTokenizer
            prepare = lambda t: ViTokenizer.tokenize(" ".join(t.split()))                     # noqa: E731
        if spec:
            model = SentenceTransformer(spec[0], device="cuda", model_kwargs={"torch_dtype": torch.float16})
            model.max_seq_length = spec[3]
            result["hf_id"] = spec[0]
            result["parameters_m"] = sum(p.numel() for p in model.parameters()) / 1e6
        for key, data in sets.items():
            if key == "zalo_full" and name not in a.full.split(","):
                continue
            found, cost = run_bm25(data) if not spec else run_dense(name, spec, data, model, prepare)
            tops = [[data["ids"][i] for i in idx] for idx, _ in found]
            again, scores = rerank(reranker, data, tops)
            result[key] = {**metrics(tops, data["questions"]), **cost, "reranked": metrics(again, data["questions"]),
                           "top": [t[:20] for t in tops], "top_scores": [s[:20] for _, s in found],
                           "reranked_scores": scores, "reranked_top": [t[:20] for t in again]}
            result[key]["questions"] = [q[0] for q in data["questions"]]
            result[key]["groups"] = [q[3] for q in data["questions"]]
            result[key]["pool"] = len(data["ids"])
            (out / f"{name}.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            m, r = result[key], result[key]["reranked"]
            print(f"{name:16} {key:6} n={m['n']} MRR@10 {m['mrr10']:.3f} {m['mrr10_ci']} hit1 {m['hit1']:.3f} "
                  f"hit10 {m['hit10']:.3f} | reranked {r['mrr10']:.3f} hit1 {r['hit1']:.3f}", flush=True)
        if spec:
            del model
            gc.collect(); torch.cuda.empty_cache()
            result["ms_query_cpu"] = cpu_ms(spec, sets["eakwp"]["questions"], prepare)
        (out / f"{name}.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
