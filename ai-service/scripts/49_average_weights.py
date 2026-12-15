"""Average the weights of the original and the fine-tuned embedding model, half and half.

    python ai-service/scripts/49_average_weights.py out/hardneg/model out/average/model

Fine-tuning on one kind of text can make a model worse on another; the average often keeps part of
both. The share is fixed at 0.5 beforehand, not searched for on a test set.
"""
import os
import sys
from pathlib import Path

import torch
from transformers import AutoModel, AutoTokenizer

ROOT = Path(os.getenv("EAKWP_ML_DIR", "C:/eakwp_ml"))
BASE = "intfloat/multilingual-e5-small"
tuned, out = ROOT / sys.argv[1], ROOT / sys.argv[2]
model, other = AutoModel.from_pretrained(BASE, dtype=torch.float32), AutoModel.from_pretrained(tuned, dtype=torch.float32)
theirs = other.state_dict()
mean = {k: (v + theirs[k]) / 2 if v.is_floating_point() else v for k, v in model.state_dict().items()}
model.load_state_dict(mean)
model.save_pretrained(out)
AutoTokenizer.from_pretrained(BASE).save_pretrained(out)
print("wrote", out, "changed tensors:", sum(not torch.equal(mean[k], theirs[k]) for k in mean), "of", len(mean))
