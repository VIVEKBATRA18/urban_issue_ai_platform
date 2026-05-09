from pathlib import Path
from typing import Dict

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC

from app.utils.constants import (
    LR_MODEL_PATH,
    RF_MODEL_PATH,
    SVM_MODEL_PATH,
)


def _train_and_save_models(x_train: np.ndarray, y_train: np.ndarray) -> Dict[str, object]:
    """Train classical models with class weighting and save the artifacts."""
    from sklearn.utils.class_weight import compute_class_weight

    class_weights = compute_class_weight(
        class_weight="balanced",
        classes=np.unique(y_train),
        y=y_train,
    )
    sample_weights = np.array([class_weights[int(label)] for label in y_train])
    class_weight_dict = dict(enumerate(class_weights))

    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=15,
        random_state=42,
        n_jobs=-1,
    )
    svm = SVC(
        probability=True,
        kernel="rbf",
        gamma="scale",
        class_weight="balanced",
        random_state=42,
    )
    lr = LogisticRegression(max_iter=500, class_weight="balanced")

    rf.fit(x_train, y_train, sample_weight=sample_weights)
    svm.fit(x_train, y_train)
    lr.fit(x_train, y_train)

    for path, model in [
        (RF_MODEL_PATH, rf),
        (SVM_MODEL_PATH, svm),
        (LR_MODEL_PATH, lr),
    ]:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, path)

    return {"random_forest": rf, "svm": svm, "logistic_regression": lr}


def load_or_create_classical_models(x_train: np.ndarray, y_train: np.ndarray) -> Dict[str, object]:
    if RF_MODEL_PATH.exists() and SVM_MODEL_PATH.exists() and LR_MODEL_PATH.exists():
        return {
            "random_forest": joblib.load(RF_MODEL_PATH),
            "svm": joblib.load(SVM_MODEL_PATH),
            "logistic_regression": joblib.load(LR_MODEL_PATH),
        }
    return _train_and_save_models(x_train=x_train, y_train=y_train)


def predict_classical(model: object, embedding_input: np.ndarray) -> tuple[int, float]:
    probabilities = model.predict_proba(embedding_input)[0]
    class_idx = int(np.argmax(probabilities))
    confidence = float(probabilities[class_idx])
    return class_idx, confidence
