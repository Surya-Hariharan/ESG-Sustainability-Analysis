"""Load an inference checkpoint that matches the public prediction inputs."""

from functools import lru_cache
import logging
from pathlib import Path
from pickle import UnpicklingError

import numpy as np

logger = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "risk_classifier.pt"
FEATURES = (
    "environment_risk_score", "social_risk_score", "governance_risk_score",
    "controversy_score", "full_time_employees",
)
CLASSES = ("Low", "Medium", "High")
FEATURE_ALIASES = {
    "Environment Risk Score": FEATURES[0],
    "Social Risk Score": FEATURES[1],
    "Governance Risk Score": FEATURES[2],
    "Controversy Score": FEATURES[3],
    "Full Time Employees": FEATURES[4],
}


class RiskModel:
    def __init__(self, path: Path):
        self.model = None
        self.info = {"status": "not_loaded", "message": "No prediction checkpoint is available."}
        if not path.is_file():
            return
        try:
            self._load(path)
        except UnpicklingError:
            self.info = {
                "status": "incompatible",
                "message": "The checkpoint could not be loaded in weights-only mode.",
            }
        except Exception:
            logger.exception("Could not load the risk checkpoint")
            self.info = {"status": "not_loaded", "message": "The prediction checkpoint could not be loaded."}

    def _load(self, path: Path) -> None:
        import torch
        from torch import nn

        checkpoint = torch.load(path, map_location="cpu", weights_only=True)
        columns = tuple(checkpoint["feature_columns"])
        feature_order = tuple(FEATURE_ALIASES.get(column, column) for column in columns)
        architecture = checkpoint["model_architecture"]
        label_mapping = checkpoint["label_mapping"]
        if (
            len(feature_order) != len(FEATURES)
            or set(feature_order) != set(FEATURES)
            or architecture["input_dim"] != len(FEATURES)
            or architecture["num_classes"] != len(CLASSES)
            or any(label_mapping.get(label) != index for index, label in enumerate(CLASSES))
        ):
            self.info = {
                "status": "incompatible",
                "message": "The checkpoint requires a different feature or class contract.",
                "feature_count": len(columns),
            }
            return

        mean = np.asarray(checkpoint["scaler_params"]["mean"], dtype=np.float32)
        scale = np.asarray(checkpoint["scaler_params"]["scale"], dtype=np.float32)
        if (
            mean.shape != (len(FEATURES),) or scale.shape != mean.shape
            or not np.isfinite(mean).all() or not np.isfinite(scale).all() or (scale <= 0).any()
        ):
            raise ValueError("Invalid scaler statistics")

        layers = []
        previous = len(FEATURES)
        for units in architecture["hidden_dims"]:
            layers.extend((
                nn.Linear(previous, units), nn.BatchNorm1d(units), nn.ReLU(),
                nn.Dropout(architecture["dropout"]),
            ))
            previous = units
        layers.append(nn.Linear(previous, len(CLASSES)))
        model = nn.Sequential(*layers)
        model.load_state_dict({key.removeprefix("network."): value for key, value in checkpoint["model_state_dict"].items()})
        model.eval()
        self.feature_order = feature_order
        self.mean = mean
        self.scale = scale
        self.model = model
        self.info = {
            "status": "loaded",
            "type": "PyTorch",
            "device": "cpu",
            "classes": list(CLASSES),
            "feature_count": len(columns),
            "features": list(columns),
            "architecture": architecture,
            "training_date": checkpoint.get("training_date", "Unknown"),
            "test_accuracy": checkpoint.get("test_accuracy"),
        }
        report = checkpoint.get("training_report")
        if report:
            self.info["test_macro_f1"] = report["held_out_metrics"]["logistic_regression"]["macro_f1"]

    def predict(self, rows: list[dict]) -> list[dict]:
        import torch

        if not rows:
            return []
        values = np.asarray([[row[column] for column in self.feature_order] for row in rows], dtype=np.float32)
        inputs = torch.from_numpy((values - self.mean) / self.scale)
        with torch.inference_mode():
            scores = self.model(inputs).softmax(dim=1).tolist()
        predictions = []
        for scores_by_class in scores:
            probabilities = dict(zip(CLASSES, scores_by_class))
            risk_level = max(probabilities, key=probabilities.__getitem__)
            predictions.append({
                "risk_level": risk_level,
                "confidence": probabilities[risk_level],
                "probabilities": probabilities,
            })
        return predictions


@lru_cache(maxsize=1)
def get_risk_model() -> RiskModel:
    return RiskModel(MODEL_PATH)
