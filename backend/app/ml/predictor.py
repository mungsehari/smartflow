from functools import lru_cache
from pathlib import Path
from typing import Any

import torch

from app.ml.model import LeadClassifierNet, vectorize

DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[2] / "ml_models" / "lead_classifier.pt"


@lru_cache(maxsize=1)
def _load_classifier(model_path: str = str(DEFAULT_MODEL_PATH)) -> tuple[LeadClassifierNet, dict[str, int], list[str]]:
    """Load the trained .pt checkpoint once per process."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"PyTorch model not found at {path}. Run 'python -m app.ml.train_lead_model' first."
        )
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    vocab: dict[str, int] = checkpoint["vocab"]
    labels: list[str] = checkpoint["labels"]
    hidden_dim: int = int(checkpoint.get("hidden_dim", 32))

    model = LeadClassifierNet(input_dim=len(vocab), hidden_dim=hidden_dim, num_classes=len(labels))
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    return model, vocab, labels


def _extract_text(payload: dict[str, Any]) -> str:
    """Build a descriptive text string from lead or generic webhook payload fields."""
    lead = payload.get("lead") if isinstance(payload.get("lead"), dict) else payload
    parts = [
        str(lead.get("name", "")),
        str(lead.get("company", "")),
        str(lead.get("source", "")),
        str(lead.get("notes", "")),
        str(lead.get("message", "")),
        str(lead.get("description", "")),
        str(lead.get("email", "")),
    ]
    return " ".join(p for p in parts if p).strip()


def predict_lead(payload: dict[str, Any], model_path: str | None = None) -> dict[str, Any]:
    """Run PyTorch inference on an incoming lead/event payload."""
    model, vocab, labels = _load_classifier(model_path or str(DEFAULT_MODEL_PATH))
    text = _extract_text(payload)
    features = vectorize(text, vocab).unsqueeze(0)

    with torch.no_grad():
        logits = model(features)
        probs = torch.softmax(logits, dim=1).squeeze(0)
        best_idx = int(torch.argmax(probs).item())

    return {
        "model": "lead_classifier.pt",
        "input_text": text,
        "label": labels[best_idx],
        "confidence": round(float(probs[best_idx].item()), 4),
        "probabilities": {
            label: round(float(probs[i].item()), 4) for i, label in enumerate(labels)
        },
    }
