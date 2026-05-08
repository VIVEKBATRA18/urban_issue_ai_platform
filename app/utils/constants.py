import os
from pathlib import Path

IMAGE_SIZE = (224, 224)
NUM_CLASSES = 3

CLASS_LABELS = {
    0: "Road Damage",
    1: "Garbage",
    2: "Water Logging",
}

CLASS_NAME_TO_ID = {name: idx for idx, name in CLASS_LABELS.items()}

MODEL_DIR = Path(__file__).resolve().parent.parent / "artifacts"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
DATA_CLASS_DIRS = {
    0: DATA_DIR / "road_damage",
    1: DATA_DIR / "garbage",
    2: DATA_DIR / "water_logging",
}

RF_MODEL_PATH = MODEL_DIR / "random_forest.joblib"
SVM_MODEL_PATH = MODEL_DIR / "svm.joblib"
LR_MODEL_PATH = MODEL_DIR / "logistic_regression.joblib"
CNN_WEIGHTS_PATH = MODEL_DIR / "cnn_classifier.weights.h5"

DEFAULT_ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@urbanissues.local")
DEFAULT_ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "ChangeMe@123")
ADMIN_TOKEN_SECRET = os.getenv("ADMIN_TOKEN_SECRET", "urban-issue-secret-key")
ADMIN_TOKEN_EXPIRY_MINUTES = int(os.getenv("ADMIN_TOKEN_EXPIRY_MINUTES", "120"))
