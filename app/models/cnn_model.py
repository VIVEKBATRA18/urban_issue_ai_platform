import tensorflow as tf
from tensorflow.keras import layers, models

from app.utils.constants import CNN_WEIGHTS_PATH, IMAGE_SIZE, NUM_CLASSES
from app.utils.preprocessing_improved import train_cnn_with_class_weights


def build_feature_extractor() -> tf.keras.Model:
    try:
        model = tf.keras.applications.MobileNetV2(
            input_shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3),
            include_top=False,
            weights="imagenet",
            pooling="avg",
        )
    except Exception:
        model = tf.keras.applications.MobileNetV2(
            input_shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3),
            include_top=False,
            weights=None,
            pooling="avg",
        )
    model.trainable = False
    return model 


def build_cnn_model() -> tf.keras.Model:
    base_model = build_feature_extractor()
    model = models.Sequential(
        [
            base_model,
            layers.Dense(128, activation="relu"),
            layers.Dropout(0.3),
            layers.Dense(NUM_CLASSES, activation="softmax"),
        ]
    )
    model.compile(
        optimizer="adam",
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def load_or_train_cnn(
    cnn_model: tf.keras.Model,
    x_train: tf.Tensor,
    y_train: tf.Tensor,
    x_val: tf.Tensor,
    y_val: tf.Tensor,
) -> tf.keras.Model:
    if CNN_WEIGHTS_PATH.exists():
        cnn_model.load_weights(CNN_WEIGHTS_PATH)
        return cnn_model

    cnn_model = train_cnn_with_class_weights(
        cnn_model,
        x_train,
        y_train,
        x_val,
        y_val,
        epochs=50,
        batch_size=32,
        output_weights_path=CNN_WEIGHTS_PATH,
    )
    return cnn_model


def predict_cnn(model: tf.keras.Model, cnn_input: tf.Tensor) -> tuple[int, float]:
    probabilities = model.predict(cnn_input, verbose=0)[0]
    class_idx = int(tf.argmax(probabilities).numpy())
    confidence = float(probabilities[class_idx])
    return class_idx, confidence
