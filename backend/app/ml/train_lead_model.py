from pathlib import Path
import torch
from torch import nn

from app.ml.model import LABELS, LeadClassifierNet, tokenize, vectorize

TRAINING_DATA: list[tuple[str, str]] = [
    # HOT_LEAD
    ("enterprise pricing demo urgent team 50 seats website", "HOT_LEAD"),
    ("need annual contract quote for company crm integration", "HOT_LEAD"),
    ("interested in pro plan schedule call today referral", "HOT_LEAD"),
    ("looking to migrate 200 users asap pricing details", "HOT_LEAD"),
    ("book demo enterprise automation workflow api access", "HOT_LEAD"),
    ("urgent requirement for agency clients multi tenant plan", "HOT_LEAD"),
    ("want to buy subscription this week send invoice", "HOT_LEAD"),
    ("cto evaluating smartflow for production jira zoho sync", "HOT_LEAD"),
    ("ready to upgrade team standard need onboarding call", "HOT_LEAD"),
    ("high volume webhook integration enterprise support", "HOT_LEAD"),
    ("requesting proposal for 100 workflows startup agency", "HOT_LEAD"),
    ("website rahul sharma enterprise demo request", "HOT_LEAD"),
    # NORMAL_LEAD
    ("just checking out features website newsletter", "NORMAL_LEAD"),
    ("student learning about automation tools", "NORMAL_LEAD"),
    ("curious how webhooks work documentation question", "NORMAL_LEAD"),
    ("small team exploring free tier options later", "NORMAL_LEAD"),
    ("general inquiry about integrations list", "NORMAL_LEAD"),
    ("looking for tutorial or blog post on fastapi", "NORMAL_LEAD"),
    ("freelancer testing personal project hobby", "NORMAL_LEAD"),
    ("comparing different tools maybe next quarter", "NORMAL_LEAD"),
    ("can you share product roadmap website", "NORMAL_LEAD"),
    ("testing signup flow hello world", "NORMAL_LEAD"),
    ("rahul sharma website", "NORMAL_LEAD"),
    ("general contact form submission", "NORMAL_LEAD"),
    # SPAM
    ("win free bitcoin crypto giveaway click link now", "SPAM"),
    ("congratulations you won lottery prize claim money", "SPAM"),
    ("cheap seo backlinks guaranteed ranking boost", "SPAM"),
    ("buy followers instant traffic promo offer", "SPAM"),
    ("work from home earn 5000 daily no experience", "SPAM"),
    ("casino bonus free spins limited time", "SPAM"),
    ("viagra pharmacy discount pills online", "SPAM"),
    ("unsubscribe test spammer bot promotional blast", "SPAM"),
    ("urgent wire transfer inheritance prince", "SPAM"),
    ("free gift card survey winner claim today", "SPAM"),
]


def build_vocab(samples: list[tuple[str, str]]) -> dict[str, int]:
    vocab: dict[str, int] = {}
    for text, _ in samples:
        for tok in tokenize(text):
            if tok not in vocab:
                vocab[tok] = len(vocab)
    return vocab


def train_and_save(output_path: Path) -> Path:
    torch.manual_seed(42)
    vocab = build_vocab(TRAINING_DATA)
    label_to_idx = {label: i for i, label in enumerate(LABELS)}

    x = torch.stack([vectorize(text, vocab) for text, _ in TRAINING_DATA])
    y = torch.tensor([label_to_idx[label] for _, label in TRAINING_DATA], dtype=torch.long)

    model = LeadClassifierNet(input_dim=len(vocab), hidden_dim=32, num_classes=len(LABELS))
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.03)

    model.train()
    for _ in range(250):
        optimizer.zero_grad()
        logits = model(x)
        loss = criterion(logits, y)
        loss.backward()
        optimizer.step()

    model.eval()
    with torch.no_grad():
        preds = model(x).argmax(dim=1)
        acc = (preds == y).float().mean().item()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "vocab": vocab,
            "labels": LABELS,
            "hidden_dim": 32,
            "train_accuracy": round(acc, 4),
        },
        output_path,
    )
    print(f"Saved PyTorch model to {output_path} (train_accuracy={acc:.4f}, vocab_size={len(vocab)})")
    return output_path


if __name__ == "__main__":
    default_out = Path(__file__).resolve().parents[2] / "ml_models" / "lead_classifier.pt"
    train_and_save(default_out)
