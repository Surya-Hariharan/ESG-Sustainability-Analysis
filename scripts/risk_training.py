"""Train a small snapshot classifier and export it to the existing API."""

from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from platform import python_version
from tempfile import TemporaryDirectory

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from backend.services.risk_model import CLASSES, FEATURES, MODEL_PATH, RiskModel
from .esg_dataset import LABELS, ROOT, SEED, class_counts, write_json

REPORT_PATH = ROOT / "reports" / "risk-evaluation.json"
CLASS_IDS = list(range(len(CLASSES)))


def model_inputs(frame):
    return frame.loc[:, list(FEATURES)].astype("float64")


def validation_candidates(train, validation):
    """Choose hyperparameters using macro F1 on validation data only."""
    features = model_inputs(train)
    target = train["target"].astype(int)
    validation_features = model_inputs(validation)
    validation_target = validation["target"].astype(int)
    results = []
    for regularization in (0.1, 1.0, 10.0):
        for class_weight in (None, "balanced"):
            model = fit_logistic(features, target, regularization, class_weight)
            predicted = model.predict(validation_features)
            results.append({
                "C": regularization,
                "class_weight": class_weight,
                "macro_f1": float(f1_score(validation_target, predicted, average="macro", zero_division=0)),
            })
    return results


def fit_logistic(features, target, regularization, class_weight):
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=regularization, class_weight=class_weight, solver="lbfgs", max_iter=2_000),
    )
    return model.fit(features, target)


def evaluate(target, predicted, probabilities=None) -> dict:
    report = classification_report(
        target, predicted, labels=CLASS_IDS, target_names=CLASSES, output_dict=True, zero_division=0,
    )
    result = {
        "accuracy": float(accuracy_score(target, predicted)),
        "macro_f1": report["macro avg"]["f1-score"],
        "balanced_accuracy": report["macro avg"]["recall"],
        "per_class": {label: report[label] for label in CLASSES},
        "confusion_matrix": confusion_matrix(target, predicted, labels=CLASS_IDS).tolist(),
    }
    if probabilities is not None:
        result["log_loss"] = float(log_loss(target, probabilities, labels=CLASS_IDS))
    return result


def compare_holdout(model, development, test) -> dict:
    """Compute all held-out metrics once the model and baselines are fixed."""
    features = model_inputs(development)
    labels = development["target"].astype(int)
    test_features = model_inputs(test)
    test_labels = test["target"].astype(int)
    majority = DummyClassifier(strategy="most_frequent").fit(features, labels)
    component_sum = features.iloc[:, :3].sum(axis=1).to_frame("component_sum")
    test_sum = test_features.iloc[:, :3].sum(axis=1).to_frame("component_sum")
    rule = DecisionTreeClassifier(max_leaf_nodes=3, min_samples_leaf=10, random_state=SEED)
    rule.fit(component_sum, labels)
    return {
        "majority_class": evaluate(test_labels, majority.predict(test_features)),
        "component_sum_tree": evaluate(test_labels, rule.predict(test_sum)),
        "logistic_regression": evaluate(test_labels, model.predict(test_features), model.predict_proba(test_features)),
    }


def export_checkpoint(model, verification_rows, report: dict, path: Path = MODEL_PATH) -> None:
    """Publish an artifact only after it passes the same loader used by FastAPI."""
    import torch

    scaler = model.named_steps["standardscaler"]
    classifier = model.named_steps["logisticregression"]
    if tuple(model.feature_names_in_) != FEATURES or tuple(classifier.classes_) != tuple(CLASS_IDS):
        raise ValueError("The trained pipeline does not match the API feature and class order.")
    checkpoint = {
        "feature_columns": list(FEATURES),
        "label_mapping": LABELS,
        "model_architecture": {"input_dim": len(FEATURES), "hidden_dims": [], "num_classes": len(CLASSES), "dropout": 0},
        "model_state_dict": {
            "0.weight": torch.tensor(classifier.coef_, dtype=torch.float32),
            "0.bias": torch.tensor(classifier.intercept_, dtype=torch.float32),
        },
        "scaler_params": {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist()},
        "training_date": datetime.now(timezone.utc).date().isoformat(),
        "test_accuracy": report["held_out_metrics"]["logistic_regression"]["accuracy"],
        "training_report": report,
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        candidate = Path(directory) / path.name
        torch.save(checkpoint, candidate)
        serving_model = RiskModel(candidate)
        if serving_model.model is None:
            raise RuntimeError(f"Prediction service rejected the checkpoint: {serving_model.info}")
        responses = serving_model.predict(verification_rows.to_dict(orient="records"))
        probabilities = [[response["probabilities"][label] for label in CLASSES] for response in responses]
        np.testing.assert_allclose(probabilities, model.predict_proba(verification_rows), atol=1e-6, rtol=1e-6)
        np.testing.assert_array_equal([response["risk_level"] for response in responses],
                                      [CLASSES[label] for label in model.predict(verification_rows)])
        candidate.replace(path)


def evaluation_report(snapshot, partitions, candidates, selected, metrics) -> dict:
    return {
        "task": "Classify the observed risk tier in a historical ESG snapshot",
        "source_sha256": snapshot.sha256,
        "features": list(FEATURES),
        "class_order": list(CLASSES),
        "raw_company_count": len(snapshot.companies),
        "eligible_company_count": len(snapshot.eligible),
        "split_seed": SEED,
        "partitions": {
            name: {"companies": len(frame), "classes": class_counts(frame)}
            for name, frame in partitions.items()
        },
        "selection_metric": "validation_macro_f1",
        "environment": {
            "python": python_version(),
            **{package: version(package) for package in ("numpy", "pandas", "scikit-learn", "torch")},
        },
        "validation_candidates": candidates,
        "selected_candidate": selected,
        "held_out_metrics": metrics,
    }


def save_evaluation(report: dict) -> None:
    write_json(REPORT_PATH, report)
