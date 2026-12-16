from pathlib import Path

import pytest

from backend.services.risk_model import CLASSES, FEATURES, RiskModel


def test_incompatible_checkpoint_is_unavailable():
    model_path = Path(__file__).resolve().parents[1] / "models" / "esg_risk_model.pt"
    model = RiskModel(model_path)
    assert model.info["status"] == "incompatible"
    assert model.model is None


def test_compatible_checkpoint_preserves_order_and_class_labels(tmp_path):
    torch = pytest.importorskip("torch")
    linear = torch.nn.Linear(5, 3)
    with torch.no_grad():
        linear.weight.zero_()
        linear.bias.zero_()
        linear.weight[2, 0] = 3

    path = tmp_path / "model.pt"
    order = tuple(reversed(FEATURES))
    torch.save({
        "feature_columns": list(order),
        "model_architecture": {"input_dim": 5, "hidden_dims": [], "num_classes": 3, "dropout": 0},
        "label_mapping": {"Low": 0, "Negligible": 0, "Medium": 1, "High": 2, "Severe": 2},
        "scaler_params": {"mean": [0] * 5, "scale": [1] * 5},
        "model_state_dict": {"network.0.weight": linear.weight, "network.0.bias": linear.bias},
    }, path)
    model = RiskModel(path)
    assert model.info["status"] == "loaded"
    rows = [dict.fromkeys(FEATURES, 0), {**dict.fromkeys(FEATURES, 0), "full_time_employees": 10}]
    first, second = model.predict(rows)
    assert tuple(second["probabilities"]) == CLASSES
    assert second["risk_level"] == "High"
    assert first["probabilities"] != second["probabilities"]
