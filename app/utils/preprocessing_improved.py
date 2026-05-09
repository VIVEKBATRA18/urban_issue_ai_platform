"""
IMPROVED IMAGE PREPROCESSING & CNN TRAINING
Replaces insufficient 2-epoch training and poor aspect ratio handling.
"""

from typing import Dict

import numpy as np
from PIL import Image, ImageEnhance
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.callbacks import (
    EarlyStopping,
    ReduceLROnPlateau,
    ModelCheckpoint,
)

from app.utils.constants import IMAGE_SIZE, CNN_WEIGHTS_PATH


# ============================================================================
# ROBUST IMAGE PREPROCESSING
# ============================================================================

def preprocess_for_models_robust(
    image: Image.Image,
    preserve_aspect_ratio: bool = True,
    normalize: bool = True,
) -> np.ndarray:
    """
    Robust preprocessing that preserves aspect ratio and handles variations.
    
    Args:
        image: PIL Image to preprocess
        preserve_aspect_ratio: If True, pad to preserve aspect ratio
        normalize: If True, apply MobileNetV2 normalization
    
    Returns:
        (1, 224, 224, 3) tensor suitable for MobileNetV2
    
    Key improvements:
        1. Preserves aspect ratio (no stretching/distortion)
        2. Pads with gray background (neutral)
        3. Applies MobileNetV2 preprocessing
        4. Ready for inference
    """
    
    if preserve_aspect_ratio:
        # Compute scaling to fit within IMAGE_SIZE while preserving aspect ratio
        img_width, img_height = image.size
        target_width, target_height = IMAGE_SIZE
        
        # Scale factor to fit the larger dimension
        scale_x = target_width / img_width
        scale_y = target_height / img_height
        scale = min(scale_x, scale_y)
        
        # New size after scaling
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        
        # Resize with high-quality resampling
        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Create canvas with neutral gray background
        canvas = Image.new("RGB", IMAGE_SIZE, color=(128, 128, 128))
        
        # Center paste the resized image
        paste_x = (target_width - new_width) // 2
        paste_y = (target_height - new_height) // 2
        canvas.paste(image, (paste_x, paste_y))
        
        image = canvas
    else:
        # Simple resize (legacy behavior)
        image = image.resize(IMAGE_SIZE, Image.Resampling.LANCZOS)
    
    # Convert to array
    image_array = np.asarray(image, dtype=np.float32)
    
    # Apply MobileNetV2 preprocessing
    if normalize:
        from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
        image_array = preprocess_input(image_array)
    
    # Add batch dimension
    cnn_input = np.expand_dims(image_array, axis=0)
    
    return cnn_input


def create_data_augmentation_generator():
    """
    Create aggressive data augmentation for training robustness.
    
    Augmentations:
        - Rotation: ±15 degrees (urban scenes vary in perspective)
        - Brightness: ±20% (lighting variation in outdoor photos)
        - Contrast: ±20% (shadows, bright spots)
        - Zoom: ±15% (distance variation)
        - Gaussian noise: 2% std (camera sensor noise)
    
    NO horizontal/vertical flip (changes semantic meaning).
    """
    
    def add_random_noise(image_array: np.ndarray) -> np.ndarray:
        noise = np.random.normal(loc=0.0, scale=6.0, size=image_array.shape)
        noisy = image_array + noise
        noisy = np.clip(noisy, 0, 255)
        return noisy

    augmentation = ImageDataGenerator(
        rotation_range=15,
        brightness_range=[0.8, 1.2],
        width_shift_range=0.15,
        height_shift_range=0.15,
        zoom_range=0.15,
        fill_mode="constant",
        cval=0,
        preprocessing_function=add_random_noise,
    )
    
    return augmentation


# ============================================================================
# IMPROVED CNN TRAINING
# ============================================================================

def train_cnn_improved(
    cnn_model: tf.keras.Model,
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    epochs: int = 50,
    batch_size: int = 32,
    output_weights_path = CNN_WEIGHTS_PATH,
) -> tf.keras.Model:
    """
    Train CNN with proper techniques:
        - 50 epochs (not 2!)
        - Batch size 32 (not 8!)
        - Data augmentation
        - Early stopping
        - Learning rate scheduling
        - Validation monitoring
    
    Returns:
        Trained model
    """
    
    print(f"\n{'='*60}")
    print(f"Training CNN with improved hyperparameters")
    print(f"{'='*60}")
    print(f"Epochs: {epochs}")
    print(f"Batch size: {batch_size}")
    print(f"Training samples: {len(x_train)}")
    print(f"Validation samples: {len(x_val)}")
    print(f"{'='*60}\n")
    
    # Compile with proper settings
    cnn_model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    
    # Data augmentation generator
    augmentation = create_data_augmentation_generator()
    
    # Callbacks
    callbacks = [
        # Early stopping: stop if val_loss doesn't improve for 10 epochs
        EarlyStopping(
            monitor="val_loss",
            patience=10,
            restore_best_weights=True,
            verbose=1,
        ),
        # Learning rate scheduling: reduce by 0.5 if no improvement for 5 epochs
        ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=5,
            min_lr=1e-6,
            verbose=1,
        ),
        # Save best weights
        ModelCheckpoint(
            str(output_weights_path),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=0,
        ),
    ]
    
    # Train with augmentation
    history = cnn_model.fit(
        augmentation.flow(x_train, y_train, batch_size=batch_size),
        epochs=epochs,
        batch_size=batch_size,
        validation_data=(x_val, y_val),
        callbacks=callbacks,
        verbose=1,
    )
    
    print(f"\n{'='*60}")
    print(f"Training complete!")
    print(f"Best validation accuracy: {max(history.history['val_accuracy']):.4f}")
    print(f"{'='*60}\n")
    
    # Load best weights
    cnn_model.load_weights(str(output_weights_path))
    
    return cnn_model


def train_cnn_with_class_weights(
    cnn_model: tf.keras.Model,
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    epochs: int = 50,
    batch_size: int = 32,
    output_weights_path = CNN_WEIGHTS_PATH,
) -> tf.keras.Model:
    """
    Train CNN with class weights to handle imbalanced data.
    
    If one class is rare, give it higher weight so model learns it better.
    
    Example:
        Road Damage: 100 samples → weight 1.0
        Garbage: 20 samples → weight 5.0
        Water Logging: 30 samples → weight 3.3
    """
    
    # Compute class weights (inverse frequency)
    from sklearn.utils.class_weight import compute_class_weight
    
    class_weights = compute_class_weight(
        class_weight="balanced",
        classes=np.unique(y_train),
        y=y_train,
    )
    class_weight_dict = dict(enumerate(class_weights))
    
    print(f"\n{'='*60}")
    print(f"Training CNN with class weights (for imbalanced data)")
    print(f"{'='*60}")
    print(f"Class weights: {class_weight_dict}")
    print(f"{'='*60}\n")
    
    # Compile
    cnn_model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    
    # Data augmentation
    augmentation = create_data_augmentation_generator()
    
    # Callbacks
    callbacks = [
        EarlyStopping(
            monitor="val_loss",
            patience=10,
            restore_best_weights=True,
            verbose=1,
        ),
        ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=5,
            min_lr=1e-6,
            verbose=1,
        ),
        ModelCheckpoint(
            str(output_weights_path),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=0,
        ),
    ]
    
    # Train with augmentation and class weights
    history = cnn_model.fit(
        augmentation.flow(x_train, y_train, batch_size=batch_size),
        epochs=epochs,
        batch_size=batch_size,
        validation_data=(x_val, y_val),
        class_weight=class_weight_dict,
        callbacks=callbacks,
        verbose=1,
    )
    
    print(f"\n{'='*60}")
    print(f"Training complete!")
    print(f"Best validation accuracy: {max(history.history['val_accuracy']):.4f}")
    print(f"{'='*60}\n")
    
    # Load best weights
    cnn_model.load_weights(str(output_weights_path))
    
    return cnn_model


# ============================================================================
# CLASSICAL MODELS WITH CLASS WEIGHTS
# ============================================================================

def train_classical_models_with_class_weights(
    x_train: np.ndarray,
    y_train: np.ndarray,
) -> Dict[str, object]:
    """
    Train classical models with class weights for imbalanced data.
    """
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.svm import SVC
    from sklearn.linear_model import LogisticRegression
    from sklearn.utils.class_weight import compute_class_weight
    import joblib
    from app.utils.constants import RF_MODEL_PATH, SVM_MODEL_PATH, LR_MODEL_PATH
    
    # Compute class weights
    class_weights = compute_class_weight(
        class_weight="balanced",
        classes=np.unique(y_train),
        y=y_train,
    )
    class_weight_dict = dict(enumerate(class_weights))
    
    print(f"\nTraining classical models with class weights: {class_weight_dict}")
    
    # Random Forest (has sample_weight parameter)
    print("Training Random Forest...")
    rf = RandomForestClassifier(
        n_estimators=100,  # More trees
        max_depth=15,  # Limit depth to prevent overfitting
        random_state=42,
    )
    sample_weights = np.array([class_weights[int(label)] for label in y_train])
    rf.fit(x_train, y_train, sample_weight=sample_weights)
    joblib.dump(rf, RF_MODEL_PATH)
    print(f"Random Forest saved to {RF_MODEL_PATH}")
    
    # SVM (has class_weight parameter)
    print("Training SVM...")
    svm = SVC(
        kernel="rbf",
        gamma="scale",
        probability=True,
        class_weight="balanced",
        random_state=42,
    )
    svm.fit(x_train, y_train)
    joblib.dump(svm, SVM_MODEL_PATH)
    print(f"SVM saved to {SVM_MODEL_PATH}")
    
    # Logistic Regression (has class_weight parameter)
    print("Training Logistic Regression...")
    lr = LogisticRegression(
        max_iter=500,
        class_weight="balanced",
        random_state=42,
    )
    lr.fit(x_train, y_train)
    joblib.dump(lr, LR_MODEL_PATH)
    print(f"Logistic Regression saved to {LR_MODEL_PATH}")
    
    return {
        "random_forest": rf,
        "svm": svm,
        "logistic_regression": lr,
    }
