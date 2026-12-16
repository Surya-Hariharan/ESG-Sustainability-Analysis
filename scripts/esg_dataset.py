"""Validate the raw snapshot and assign labeled companies to fixed partitions."""

from dataclasses import dataclass
import hashlib
from io import BytesIO
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
from sklearn.model_selection import train_test_split

from backend.services.risk_model import CLASSES, FEATURES

ROOT = Path(__file__).resolve().parents[1]
RAW_DATA = ROOT / "data" / "raw" / "dataset.csv"
SPLIT_MANIFEST = ROOT / "data" / "processed" / "risk_split.json"
SEED = 42

INPUT_COLUMNS = dict(zip(
    ("Environment Risk Score", "Social Risk Score", "Governance Risk Score",
     "Controversy Score", "Full Time Employees"),
    FEATURES,
    strict=True,
))
LABELS = {
    "Low": 0, "Negligible": 0, "Medium": 1, "High": 2, "Severe": 2,
}
LIMITS = ((0, 100), (0, 100), (0, 100), (1, 5), (0, 2_147_483_647))
PARTITIONS = ("train", "validation", "test")


@dataclass(frozen=True)
class Snapshot:
    companies: pd.DataFrame
    sha256: str
    source_missing: pd.Series
    invalid_features: pd.Series

    @property
    def eligible(self) -> pd.DataFrame:
        return self.companies.dropna(subset=[*FEATURES, "target"]).sort_index()


def read_snapshot(path: Path = RAW_DATA) -> Snapshot:
    content = path.read_bytes()
    required = ["Symbol", "Sector", "ESG Risk Level", *INPUT_COLUMNS]
    frame = pd.read_csv(BytesIO(content), usecols=required, dtype="string", encoding="utf-8-sig")
    tickers = frame.pop("Symbol").str.strip().str.upper()
    if tickers.isna().any() or tickers.eq("").any() or not tickers.is_unique:
        raise ValueError("The snapshot must have exactly one row per non-empty ticker.")
    frame.index = pd.Index(tickers, name="ticker")
    frame = frame.rename(columns={"Sector": "sector", "ESG Risk Level": "source_label", **INPUT_COLUMNS})
    for column in frame:
        frame[column] = frame[column].str.strip().replace("", pd.NA)
    source_missing = frame[[*FEATURES, "source_label"]].isna().sum()

    unknown_labels = sorted(set(frame["source_label"].dropna()) - LABELS.keys())
    if unknown_labels:
        raise ValueError(f"Unrecognized ESG risk labels: {unknown_labels}")
    frame["target"] = frame["source_label"].map(LABELS).astype("Int64")

    invalid_features = {}
    for feature, (lower, upper) in zip(FEATURES, LIMITS, strict=True):
        original = frame[feature]
        normalized = original.str.replace(",", "", regex=False) if feature == "full_time_employees" else original
        values = pd.to_numeric(normalized, errors="coerce")
        valid = values.between(lower, upper).fillna(False)
        if feature == "full_time_employees":
            valid &= values.mod(1).eq(0).fillna(False)
        invalid_features[feature] = int((original.notna() & ~valid).sum())
        frame[feature] = values.where(valid)
    return Snapshot(frame, hashlib.sha256(content).hexdigest(), source_missing, pd.Series(invalid_features))


def split_companies(snapshot: Snapshot) -> dict[str, list[str]]:
    eligible = snapshot.eligible
    if set(eligible["target"]) != set(range(len(CLASSES))):
        raise ValueError("All three risk classes are required among the complete labeled rows.")
    train, remaining = train_test_split(
        eligible, test_size=0.4, random_state=SEED, stratify=eligible["target"],
    )
    validation, test = train_test_split(
        remaining, test_size=0.5, random_state=SEED, stratify=remaining["target"],
    )
    return dict(zip(PARTITIONS, (train.index.tolist(), validation.index.tolist(), test.index.tolist()), strict=True))


def class_counts(frame: pd.DataFrame) -> dict[str, int]:
    counts = frame["target"].value_counts()
    return {label: int(counts.get(index, 0)) for index, label in enumerate(CLASSES)}


def verify_partitions(snapshot: Snapshot, partitions: dict[str, list[str]]) -> dict[str, pd.DataFrame]:
    eligible = snapshot.eligible
    if set(partitions) != set(PARTITIONS):
        raise ValueError("The manifest must contain train, validation and test partitions.")
    tickers = [ticker for name in PARTITIONS for ticker in partitions[name]]
    if len(tickers) != len(set(tickers)) or set(tickers) != set(eligible.index):
        raise ValueError("Partitions must be disjoint and cover the complete labeled rows exactly once.")
    frames = {name: eligible.loc[partitions[name]] for name in PARTITIONS}
    if any(not all(class_counts(frame).values()) for frame in frames.values()):
        raise ValueError("Every partition must contain each risk class.")
    return frames


def save_split(snapshot: Snapshot, partitions: dict[str, list[str]]) -> None:
    verify_partitions(snapshot, partitions)
    write_json(SPLIT_MANIFEST, {
        "version": 1,
        "source_sha256": snapshot.sha256,
        "seed": SEED,
        "features": list(FEATURES),
        "label_mapping": LABELS,
        "partitions": partitions,
    })


def load_split(snapshot: Snapshot) -> dict[str, pd.DataFrame]:
    if not SPLIT_MANIFEST.is_file():
        raise FileNotFoundError("Run notebook 02 to generate the local split manifest.")
    manifest = json.loads(SPLIT_MANIFEST.read_text(encoding="utf-8"))
    if (
        manifest.get("version") != 1 or manifest.get("source_sha256") != snapshot.sha256
        or manifest.get("seed") != SEED or manifest.get("features") != list(FEATURES)
        or manifest.get("label_mapping") != LABELS
    ):
        raise ValueError("The split manifest does not match this snapshot or feature contract. Rerun notebook 02.")
    return verify_partitions(snapshot, manifest["partitions"])


def write_json(path: Path, payload: dict) -> None:
    encoded = json.dumps(payload, indent=2, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as temporary:
        staging = Path(temporary.name)
        try:
            temporary.write(encoded)
            temporary.close()
            staging.replace(path)
        finally:
            staging.unlink(missing_ok=True)
