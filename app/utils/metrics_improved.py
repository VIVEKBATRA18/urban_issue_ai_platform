"""
IMPROVED METRICS - Per-class evaluation with detailed analysis
Replaces the generic weighted metrics that hide class-specific issues.
"""

from typing import Dict
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)

from app.models.loader import ModelRegistry
from app.utils.constants import CLASS_LABELS

# Cache
METRICS_CACHE: Dict[str, Dict] = {}
EVAL_ARTIFACTS_CACHE: Dict[str, np.ndarray] = {}


def _compute_per_class_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_labels: Dict[int, str]
) -> Dict[str, Dict[str, float]]:
    """
    Compute per-class precision, recall, F1-score, support.
    
    Returns:
        {
            "Road Damage": {
                "accuracy": 0.81,
                "precision": 0.85,
                "recall": 0.81,
                "f1_score": 0.83,
                "support": 37
            },
            ...
        }
    """
    per_class_metrics = {}
    
    for class_id, class_name in class_labels.items():
        # One-vs-rest metrics for this class
        y_true_binary = (y_true == class_id).astype(int)
        y_pred_binary = (y_pred == class_id).astype(int)
        
        # Support = number of samples in this class
        support = int(np.sum(y_true_binary))
        
        # Skip if no samples in this class
        if support == 0:
            per_class_metrics[class_name] = {
                "precision": 0.0,
                "recall": 0.0,
                "f1_score": 0.0,
                "support": 0,
            }
            continue
        
        per_class_metrics[class_name] = {
            "precision": round(float(precision_score(y_true_binary, y_pred_binary, zero_division=0)), 4),
            "recall": round(float(recall_score(y_true_binary, y_pred_binary, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_true_binary, y_pred_binary, zero_division=0)), 4),
            "support": support,
        }
    
    return per_class_metrics


def _compute_weighted_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """
    Compute overall weighted metrics.
    """
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_weighted": round(
            float(precision_score(y_true, y_pred, average="weighted", zero_division=0)), 4
        ),
        "recall_weighted": round(
            float(recall_score(y_true, y_pred, average="weighted", zero_division=0)), 4
        ),
        "f1_score_weighted": round(
            float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4
        ),
        "precision_macro": round(
            float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4
        ),
        "recall_macro": round(
            float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4
        ),
        "f1_score_macro": round(
            float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4
        ),
    }


def _analyze_confusion_details(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_labels: Dict[int, str]
) -> Dict[str, object]:
    """
    Analyze confusion matrix in detail to identify problem areas.
    
    Returns:
        {
            "most_confused_pair": ("Garbage", "Road Damage", 8),  # (actual, predicted, count)
            "false_positives": {"Road Damage": 5, ...},
            "false_negatives": {"Garbage": 8, ...},
            ...
        }
    """
    
    cm = confusion_matrix(y_true, y_pred, labels=list(class_labels.keys()))
    
    # Find most confused class pair
    max_off_diagonal = 0
    most_confused = None
    false_positives_dict = {}
    false_negatives_dict = {}
    
    for i in range(cm.shape[0]):
        actual_class = class_labels[i]
        
        # False negatives for this class (row sum - diagonal)
        fn = np.sum(cm[i, :]) - cm[i, i]
        false_negatives_dict[actual_class] = int(fn)
        
        # False positives for this class (col sum - diagonal)
        fp = np.sum(cm[:, i]) - cm[i, i]
        false_positives_dict[actual_class] = int(fp)
        
        # Find largest off-diagonal element
        for j in range(cm.shape[1]):
            if i != j and cm[i, j] > max_off_diagonal:
                max_off_diagonal = cm[i, j]
                most_confused = (actual_class, class_labels[j], int(cm[i, j]))
    
    return {
        "confusion_matrix": cm.tolist(),
        "most_confused_pair": {
            "actual_class": most_confused[0] if most_confused else None,
            "predicted_as": most_confused[1] if most_confused else None,
            "count": most_confused[2] if most_confused else 0,
        },
        "false_positives": false_positives_dict,
        "false_negatives": false_negatives_dict,
    }


def get_evaluation_artifacts(registry: ModelRegistry | None = None) -> Dict[str, np.ndarray]:
    """
    Get cached evaluation artifacts (validation set predictions).
    """
    global EVAL_ARTIFACTS_CACHE
    if EVAL_ARTIFACTS_CACHE:
        return EVAL_ARTIFACTS_CACHE

    if registry is None or not registry.eval_artifacts:
        raise ValueError("Evaluation artifacts unavailable. Ensure models are loaded first.")

    EVAL_ARTIFACTS_CACHE = registry.eval_artifacts
    return EVAL_ARTIFACTS_CACHE


def compute_metrics(registry: ModelRegistry | None = None) -> Dict[str, Dict]:
    """
    Compute comprehensive metrics including per-class and confusion analysis.
    
    Returns:
        {
            "cnn": {
                "overall": {...},
                "per_class": {...},
                "confusion_analysis": {...}
            },
            ...
        }
    """
    global METRICS_CACHE
    if METRICS_CACHE:
        return METRICS_CACHE

    artifacts = get_evaluation_artifacts(registry)
    y_val = artifacts["y_true"]
    
    METRICS_CACHE = {}
    
    for model_name, y_pred_key in [
        ("cnn", "cnn_pred"),
        ("random_forest", "random_forest_pred"),
        ("svm", "svm_pred"),
        ("logistic_regression", "logistic_regression_pred"),
    ]:
        y_pred = artifacts[y_pred_key]
        
        METRICS_CACHE[model_name] = {
            "overall": _compute_weighted_metrics(y_val, y_pred),
            "per_class": _compute_per_class_metrics(y_val, y_pred, CLASS_LABELS),
            "confusion_analysis": _analyze_confusion_details(y_val, y_pred, CLASS_LABELS),
        }
    
    return METRICS_CACHE


def get_metrics() -> Dict[str, Dict]:
    """Return cached metrics (compute if missing)."""
    if not METRICS_CACHE:
        return compute_metrics()
    return METRICS_CACHE


def get_label_indices() -> list[int]:
    """Return deterministic label ordering indices for evaluation outputs."""
    return list(CLASS_LABELS.keys())


def get_model_comparison() -> Dict[str, object]:
    """
    Compare all models side-by-side for quick analysis.
    
    Returns:
        {
            "best_overall": "random_forest",
            "best_accuracy": 0.85,
            "ranking": [
                {"model": "random_forest", "accuracy": 0.85},
                ...
            ],
            "problematic_classes": ["Garbage"],
        }
    """
    metrics = get_metrics()
    
    # Rank models by overall accuracy
    ranking = []
    for model_name, model_metrics in metrics.items():
        ranking.append({
            "model": model_name,
            "accuracy": model_metrics["overall"]["accuracy"],
            "f1_weighted": model_metrics["overall"]["f1_score_weighted"],
        })
    
    ranking.sort(key=lambda x: x["accuracy"], reverse=True)
    
    # Find problematic classes (F1 < 0.70 in any model)
    problematic_classes = set()
    for model_name, model_metrics in metrics.items():
        for class_name, class_metrics in model_metrics["per_class"].items():
            if class_metrics["f1_score"] < 0.70:
                problematic_classes.add(class_name)
    
    return {
        "best_model": ranking[0]["model"] if ranking else None,
        "best_accuracy": ranking[0]["accuracy"] if ranking else 0,
        "ranking": ranking,
        "problematic_classes": sorted(list(problematic_classes)),
    }
