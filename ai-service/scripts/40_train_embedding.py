"""Fine-tune the embedding model on the public Zalo legal retrieval set (GreenNode copy, MIT).

Runs outside the containers, on a machine with a GPU, in its own virtual environment:

    python ai-service/scripts/40_train_embedding.py --run inbatch
    python ai-service/scripts/40_train_embedding.py --run hardneg --hard-negatives 1

Data folder (EAKWP_ML_DIR, default C:/eakwp_ml): data/corpus.jsonl, queries.jsonl,
qrels_train.jsonl, qrels_test.jsonl. The test qrels are only read to drop the questions
that also occur in them; they are never used for training or for choosing a run.
Writes out/<run>/log.json (loss and dev MRR) and the weights of the best epoch.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

ROOT = Path(os.getenv("EAKWP_ML_DIR", "C:/eakwp_ml"))
BASE = "intfloat/multilingual-e5-small"


def load(name):
    return [json.loads(line) for line in (ROOT / "data" / name).open(encoding="utf-8")]


def read_data(dev_share=0.1, seed=42):
    """Question -> gold articles, split so that no gold article is in two sets."""
    corpus = {c["_id"]: f"{c['title']}\n{c['text']}" for c in load("corpus.jsonl")}
    questions = {q["_id"]: q["text"] for q in load("queries.jsonl")}
    test = {r["query-id"] for r in load("qrels_test.jsonl")}
    gold: dict[str, list[str]] = {}
    for r in load("qrels_train.jsonl"):
        if r["query-id"] not in test:
            gold.setdefault(r["query-id"], []).append(r["corpus-id"])
    articles = sorted({a for ids in gold.values() for a in ids})
    random.Random(seed).shuffle(articles)
    dev_articles = set(articles[: int(len(articles) * dev_share)])
    dev = {q: a for q, a in gold.items() if set(a) & dev_articles}
    held = {a for ids in dev.values() for a in ids}
    train = {q: a for q, a in gold.items() if not set(a) & held}
    return corpus, questions, train, dev


class Encoder:
    def __init__(self, name=BASE, max_len=256):
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModel.from_pretrained(name).cuda()
        self.max_len = max_len

    def __call__(self, texts):
        batch = self.tok(texts, padding=True, truncation=True, max_length=self.max_len, return_tensors="pt").to("cuda")
        hidden = self.model(**batch).last_hidden_state
        mask = batch["attention_mask"].unsqueeze(-1)
        return F.normalize((hidden * mask).sum(1) / mask.sum(1), dim=-1)      # mean pooling, unit length

    @torch.no_grad()
    def encode(self, texts, batch=64):
        self.model.eval()
        order = sorted(range(len(texts)), key=lambda i: -len(texts[i]))
        out = np.zeros((len(texts), self.model.config.hidden_size), dtype=np.float32)
        for i in range(0, len(order), batch):
            ids = order[i: i + batch]
            with torch.autocast("cuda", dtype=torch.float16):
                out[ids] = self([texts[j] for j in ids]).float().cpu().numpy()
        return out


def info_nce(questions, passages, tau, also_gold=None):
    """Passage i is the answer of question i; every other passage in the batch is a negative,
    except one that also answers the question (`also_gold`), which is left out."""
    scores = questions @ passages.T / tau
    if also_gold is not None:
        scores = scores.masked_fill(also_gold, float("-inf"))
    return F.cross_entropy(scores, torch.arange(len(questions), device=scores.device))


def evaluate(enc, questions, dev, corpus, pool, tau):
    q = enc.encode(["query: " + questions[i] for i in dev])
    p = enc.encode(["passage: " + corpus[a] for a in pool])
    where = {a: i for i, a in enumerate(pool)}
    scores = q @ p.T
    ranks, losses = [], []
    for row, gold in zip(scores, dev.values()):
        best = max(row[where[a]] for a in gold)
        ranks.append(int((row > best).sum()) + 1)
    firsts = [where[g[0]] for g in dev.values()]
    for i in range(0, len(q) - 31, 32):                                        # same batch size as training
        s = torch.tensor(q[i: i + 32] @ p[firsts[i: i + 32]].T / tau)
        losses.append(F.cross_entropy(s, torch.arange(32)).item())
    return {"mrr10": float(np.mean([1 / r if r <= 10 else 0 for r in ranks])),
            "recall1": float(np.mean([r <= 1 for r in ranks])),
            "recall10": float(np.mean([r <= 10 for r in ranks])), "loss": float(np.mean(losses))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--tau", type=float, default=0.05)
    ap.add_argument("--hard-negatives", type=int, default=0)
    ap.add_argument("--train-embeddings", action="store_true", help="also update the word table (96 M weights)")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed)
    out = ROOT / "out" / a.run
    out.mkdir(parents=True, exist_ok=True)

    corpus, questions, train, dev = read_data()
    gold_dev = {x for g in dev.values() for x in g}
    rest = sorted(set(corpus) - gold_dev)
    pool = sorted(gold_dev) + random.Random(1).sample(rest, 10000)
    enc = Encoder()
    if not a.train_embeddings:
        enc.model.embeddings.word_embeddings.weight.requires_grad_(False)
    enc.model.gradient_checkpointing_enable()
    weights = [p for p in enc.model.parameters() if p.requires_grad]
    n_train = sum(p.numel() for p in weights)

    negatives: dict[str, list[str]] = {}
    if a.hard_negatives:                        # articles the untrained model ranks high but that are not the answer
        ids = list(corpus)
        p = torch.tensor(enc.encode(["passage: " + corpus[i] for i in ids]))
        q = torch.tensor(enc.encode(["query: " + questions[i] for i in train]))
        top = (q @ p.T).topk(30, dim=1).indices.tolist()
        for qid, row in zip(train, top):
            negatives[qid] = [ids[j] for j in row if ids[j] not in train[qid]][4:]
        del p, q

    pairs = [(q, x) for q, g in train.items() for x in g]
    steps = a.epochs * (len(pairs) // a.batch)
    opt = torch.optim.AdamW(weights, lr=a.lr, weight_decay=0.01)
    warm = max(1, steps // 10)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min((s + 1) / warm, max(0.0, (steps - s) / (steps - warm))))
    scaler = torch.amp.GradScaler("cuda")
    log = {"args": vars(a), "base": BASE, "questions_train": len(train), "pairs_train": len(pairs),
           "questions_dev": len(dev), "dev_pool": len(pool), "trainable_parameters": n_train,
           "total_parameters": sum(p.numel() for p in enc.model.parameters()), "steps": [], "epochs": []}
    log["epochs"].append({"epoch": 0, **evaluate(enc, questions, dev, corpus, pool, a.tau)})
    print(json.dumps({k: v for k, v in log.items() if k != "steps"}), flush=True)
    best, step, started = log["epochs"][0]["mrr10"], 0, time.time()
    for epoch in range(1, a.epochs + 1):
        random.shuffle(pairs)
        enc.model.train()
        running = []
        for i in range(0, len(pairs) - a.batch + 1, a.batch):
            batch = pairs[i: i + a.batch]
            used = [x for _, x in batch]
            for qid, _ in batch:
                used += random.sample(negatives.get(qid, []), a.hard_negatives)
            also_gold = torch.tensor([[x in train[qid] and j != k for j, x in enumerate(used)]
                                      for k, (qid, _) in enumerate(batch)], device="cuda")
            with torch.autocast("cuda", dtype=torch.float16):
                q = enc(["query: " + questions[qid] for qid, _ in batch])
                p = enc(["passage: " + corpus[x] for x in used])
            loss = info_nce(q.float(), p.float(), a.tau, also_gold)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(weights, 1.0)
            scaler.step(opt); scaler.update(); sched.step()
            step += 1
            running.append(loss.item())
            if not math.isfinite(running[-1]):
                raise SystemExit("loss is not finite")
            log["steps"].append({"step": step, "loss": running[-1], "lr": sched.get_last_lr()[0]})
        row = {"epoch": epoch, "train_loss": float(np.mean(running)),
               **evaluate(enc, questions, dev, corpus, pool, a.tau), "seconds": round(time.time() - started)}
        log["epochs"].append(row)
        print(json.dumps(row), flush=True)
        if row["mrr10"] > best:
            best = row["mrr10"]
            log["best_epoch"] = epoch
            enc.model.save_pretrained(out / "model"); enc.tok.save_pretrained(out / "model")
        (out / "log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    log["gpu"] = torch.cuda.get_device_name(0)
    log["peak_memory_mb"] = round(torch.cuda.max_memory_allocated() / 2**20)
    (out / "log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
