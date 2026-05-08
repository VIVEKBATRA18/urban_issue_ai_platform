from typing import Dict

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from app.models.loader import ModelRegistry
from app.utils.constants import CLASS_LABELS

METRICS_CACHE: Dict[str, Dict[str, float]] = {}
EVAL_ARTIFACTS_CACHE: Dict[str, np.ndarray] = {}


def _score(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute consistent weighted metrics for multiclass classification."""
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
    }


def get_evaluation_artifacts(registry: ModelRegistry | None = None) -> Dict[str, np.ndarray]:
    """
    Build and cache validation labels + predictions used by all evaluation endpoints.
    This ensures metrics and confusion matrices use the exact same data split.
    """
    global EVAL_ARTIFACTS_CACHE
    if EVAL_ARTIFACTS_CACHE:
        return EVAL_ARTIFACTS_CACHE

    if registry is None or not registry.eval_artifacts:
        raise ValueError("Evaluation artifacts unavailable. Ensure models are loaded first.")

    EVAL_ARTIFACTS_CACHE = registry.eval_artifacts
    return EVAL_ARTIFACTS_CACHE


def compute_metrics(registry: ModelRegistry | None = None) -> Dict[str, Dict[str, float]]:
    """
    Compute evaluation metrics once and cache in memory.
    Classical models are evaluated by training/predicting on synthetic split.
    CNN metrics are computed from reproducible simulated validation predictions.
    """
    global METRICS_CACHE
    if METRICS_CACHE:
        return METRICS_CACHE

    artifacts = get_evaluation_artifacts(registry)
    y_val = artifacts["y_true"]
    cnn_pred = artifacts["cnn_pred"]
    rf_pred = artifacts["random_forest_pred"]
    svm_pred = artifacts["svm_pred"]
    lr_pred = artifacts["logistic_regression_pred"]

    METRICS_CACHE = {
        "cnn": _score(y_val, cnn_pred),
        "random_forest": _score(y_val, rf_pred),
        "svm": _score(y_val, svm_pred),
        "logistic_regression": _score(y_val, lr_pred),
    }
    return METRICS_CACHE


def get_metrics() -> Dict[str, Dict[str, float]]:
    """Return cached metrics (compute if missing)."""
    if not METRICS_CACHE:
        return compute_metrics()
    return METRICS_CACHE


def get_label_indices() -> list[int]:
    """Return deterministic label ordering indices for evaluation outputs."""
    return list(CLASS_LABELS.keys())
