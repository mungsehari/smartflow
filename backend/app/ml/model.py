import re
import torch
from torch import nn

LABELS = ["HOT_LEAD", "NORMAL_LEAD", "SPAM"]

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer."""
    return _TOKEN_RE.findall(text.lower())


def vectorize(text: str, vocab: dict[str, int]) -> torch.Tensor:
    """Convert text into a normalized bag-of-words float tensor."""
    vec = torch.zeros(len(vocab), dtype=torch.float32)
    tokens = tokenize(text)
    if not tokens:
        return vec
    for tok in tokens:
        idx = vocab.get(tok)
        if idx is not None:
            vec[idx] += 1.0
    norm = vec.norm(p=2)
    if norm > 0:
        vec = vec / norm
    return vec


class LeadClassifierNet(nn.Module):
    """Lightweight MLP classifier for lead priority & intent scoring."""

    def __init__(self, input_dim: int, hidden_dim: int = 32, num_classes: int = 3) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)
