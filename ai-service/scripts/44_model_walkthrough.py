"""What E5-Small does with one real question, step by step, for the figures of chapter 3.

    python ai-service/scripts/44_model_walkthrough.py            (same environment as 40_train_embedding.py)

Writes out/walkthrough.json: tokens and their ids, attention of every layer (mean of the heads),
the sentence vector, and its cosine with real passages of the knowledge base.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

ROOT = Path(os.getenv("EAKWP_ML_DIR", "C:/eakwp_ml"))
NAME = "intfloat/multilingual-e5-small"
QUESTION = "Hội đồng Quản trị gồm bao nhiêu thành viên?"


def main():
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME, attn_implementation="eager").eval()
    batch = tok("query: " + QUESTION, return_tensors="pt")
    with torch.no_grad():
        out = model(**batch, output_attentions=True, output_hidden_states=True)

    def encode(texts):
        b = tok(texts, padding=True, truncation=True, max_length=512, return_tensors="pt")
        with torch.no_grad():
            h = model(**b).last_hidden_state
        m = b["attention_mask"].unsqueeze(-1)
        return F.normalize((h * m).sum(1) / m.sum(1), dim=-1)

    rows = json.loads((ROOT / "data/eakwp_chunks.json").read_text(encoding="utf-8"))["rows"]
    q = encode(["query: " + QUESTION])[0]
    vectors = torch.cat([encode(["passage: " + " ".join(r["text"].split()) for r in rows[i: i + 32]]) for i in range(0, len(rows), 32)])
    cos = vectors @ q
    order = cos.argsort(descending=True).tolist()
    result = {
        "question": QUESTION, "tokens": tok.convert_ids_to_tokens(batch["input_ids"][0]),
        "ids": batch["input_ids"][0].tolist(),
        "embedding_shape": list(model.embeddings.word_embeddings.weight.shape),
        "attention": [a[0].mean(0).tolist() for a in out.attentions],
        "vector": q.tolist(),
        "cosine_min_mean_max": [cos.min().item(), cos.mean().item(), cos.max().item()],
        "ranking": [{"rank": i + 1, "id": rows[j]["id"], "title": rows[j]["title"], "section": rows[j]["section_path"],
                     "cosine": cos[j].item(), "text": rows[j]["text"][:400]} for i, j in enumerate(order[:20] + order[len(order) // 2: len(order) // 2 + 3] + order[-3:])],
    }
    (ROOT / "out/walkthrough.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    print(result["tokens"], result["cosine_min_mean_max"])
    for r in result["ranking"]:
        print(f"{r['rank']:>3} {r['cosine']:.4f} {r['title'][:50]} | {str(r['section'])[-70:]}")


if __name__ == "__main__":
    main()
