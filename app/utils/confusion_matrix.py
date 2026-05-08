from typing import Dict, List

from sklearn.metrics import confusion_matrix

from app.models.loader import ModelRegistry
from app.utils.constants import CLASS_LABELS
from app.utils.metrics import get_evaluation_artifacts, get_label_indices

CONFUSION_MATRIX_CACHE: Dict[str, List[List[int]] | List[str]] = {}


def compute_confusion_matrices(registry: ModelRegistry | None = None) -> Dict[str, List[List[int]] | List[str]]:
    """
    Compute confusion matrices for all models once and cache in memory.
    Uses the same validation split/predictions as metrics computation.
    """
    global CONFUSION_MATRIX_CACHE
    if CONFUSION_MATRIX_CACHE:
        return CONFUSION_MATRIX_CACHE

    artifacts = get_evaluation_artifacts(registry)
    y_true = artifacts["y_true"]
    labels = get_label_indices()
    label_names = [CLASS_LABELS[idx] for idx in labels]

    cnn_cm = confusion_matrix(y_true, artifacts["cnn_pred"], labels=labels)
    rf_cm = confusion_matrix(y_true, artifacts["random_forest_pred"], labels=labels)
    svm_cm = confusion_matrix(y_true, artifacts["svm_pred"], labels=labels)
    lr_cm = confusion_matrix(y_true, artifacts["logistic_regression_pred"], labels=labels)

    CONFUSION_MATRIX_CACHE = {
        "labels": label_names,
        "cnn": cnn_cm.tolist(),
        "random_forest": rf_cm.tolist(),
        "svm": svm_cm.tolist(),
        "logistic_regression": lr_cm.tolist(),
    }
    return CONFUSION_MATRIX_CACHE


def get_confusion_matrices() -> Dict[str, List[List[int]] | List[str]]:
    """Return cached confusion matrices (compute if missing)."""
    if not CONFUSION_MATRIX_CACHE:
        return compute_confusion_matrices()
    return CONFUSION_MATRIX_CACHE
