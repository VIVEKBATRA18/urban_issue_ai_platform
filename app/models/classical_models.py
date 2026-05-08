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
    rf = RandomForestClassifier(n_estimators=80, random_state=42)
    svm = SVC(probability=True, kernel="rbf", gamma="scale", random_state=42)
    lr = LogisticRegression(max_iter=300)

    rf.fit(x_train, y_train)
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
