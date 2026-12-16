"""Model inputs and preprocessing. The same code builds features for training and serving."""

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

# Public profile information that exists for any company, rated or not.
FEATURES = ["sector", "industry", "employees", "description"]

# Columns that are the rating provider's own output (or identifiers). Using them would leak the target.
EXCLUDED = [
    "environment_risk_score",
    "social_risk_score",
    "governance_risk_score",
    "esg_risk_percentile",
    "esg_risk_level",
    "controversy_level",
    "controversy_score",
    "symbol",
    "name",
    "address",
]


def build_preprocessor(text_components: int | None = None) -> ColumnTransformer:
    """One-hot sector/industry, log employees, TF-IDF description.

    text_components compresses TF-IDF with SVD (dense input for tree models); None keeps it sparse.
    """
    text = TfidfVectorizer(min_df=2, max_df=0.9, ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
    if text_components:
        text = make_pipeline(text, TruncatedSVD(n_components=text_components, random_state=0))
    employees = make_pipeline(
        SimpleImputer(strategy="median"),
        FunctionTransformer(np.log1p, feature_names_out="one-to-one"),
        StandardScaler(),
    )
    return ColumnTransformer(
        [
            ("sector", OneHotEncoder(handle_unknown="ignore"), ["sector"]),
            ("industry", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=2), ["industry"]),
            ("employees", employees, ["employees"]),
            ("text", text, "description"),
        ],
        sparse_threshold=0.0 if text_components else 0.3,
    )


def model_input(df):
    """Select exactly the model features, in a fixed order."""
    return df[FEATURES].copy()

