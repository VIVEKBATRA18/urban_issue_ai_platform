from dataclasses import dataclass

from app.models.classical_models import load_or_create_classical_models
from app.models.cnn_model import build_cnn_model, build_feature_extractor, load_or_train_cnn
from app.utils.dataset import load_dataset
from app.utils.image_preprocessing import preprocess_batch
from sklearn.model_selection import train_test_split


@dataclass
class ModelRegistry:
    cnn: object
    feature_extractor: object
    random_forest: object
    svm: object
    logistic_regression: object
    eval_artifacts: dict


def load_all_models() -> ModelRegistry:
    raw_images, labels = load_dataset()
    x_train_raw, x_val_raw, y_train, y_val = train_test_split(
        raw_images, labels, test_size=0.2, random_state=42, stratify=labels
    )

    x_train = preprocess_batch(x_train_raw)
    x_val = preprocess_batch(x_val_raw)

    feature_extractor = build_feature_extractor()
    cnn_model = load_or_train_cnn(build_cnn_model(), x_train, y_train, x_val, y_val)

    train_embeddings = feature_extractor.predict(x_train, verbose=0)
    val_embeddings = feature_extractor.predict(x_val, verbose=0)

    classical = load_or_create_classical_models(x_train=train_embeddings, y_train=y_train)

    eval_artifacts = {
        "y_true": y_val,
        "cnn_pred": cnn_model.predict(x_val, verbose=0).argmax(axis=1),
        "random_forest_pred": classical["random_forest"].predict(val_embeddings),
        "svm_pred": classical["svm"].predict(val_embeddings),
        "logistic_regression_pred": classical["logistic_regression"].predict(val_embeddings),
    }
    return ModelRegistry(
        cnn=cnn_model,
        feature_extractor=feature_extractor,
        random_forest=classical["random_forest"],
        svm=classical["svm"],
        logistic_regression=classical["logistic_regression"],
        eval_artifacts=eval_artifacts,
    )
