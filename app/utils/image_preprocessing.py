from io import BytesIO
from typing import Tuple

import numpy as np
from PIL import Image
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

from app.utils.constants import IMAGE_SIZE


def read_image(image_bytes: bytes) -> Image.Image:
    """Convert uploaded bytes into an RGB PIL image."""
    return Image.open(BytesIO(image_bytes)).convert("RGB")


def preprocess_for_models(image: Image.Image) -> np.ndarray:
    """
    Prepare image tensor for CNN/embedding models.

    Returns:
        cnn_input: (1, 224, 224, 3) MobileNetV2-preprocessed tensor
    """
    resized = image.resize(IMAGE_SIZE)
    image_array = np.asarray(resized, dtype=np.float32)
    image_array = preprocess_input(image_array)

    cnn_input = np.expand_dims(image_array, axis=0)
    return cnn_input


def preprocess_batch(raw_images: np.ndarray) -> np.ndarray:
    """Preprocess batch of raw uint8 images for MobileNetV2."""
    return preprocess_input(raw_images.astype(np.float32))
