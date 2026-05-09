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
    Prepare image tensor for CNN/embedding models using robust preprocessing.

    This preserves aspect ratio, pads to a neutral background, and applies
    MobileNetV2 normalization.
    """
    target_width, target_height = IMAGE_SIZE
    img_width, img_height = image.size

    scale = min(target_width / img_width, target_height / img_height)
    new_width = int(img_width * scale)
    new_height = int(img_height * scale)

    resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", IMAGE_SIZE, color=(128, 128, 128))
    paste_x = (target_width - new_width) // 2
    paste_y = (target_height - new_height) // 2
    canvas.paste(resized, (paste_x, paste_y))

    image_array = np.asarray(canvas, dtype=np.float32)
    image_array = preprocess_input(image_array)

    cnn_input = np.expand_dims(image_array, axis=0)
    return cnn_input


def preprocess_batch(raw_images: np.ndarray) -> np.ndarray:
    """Preprocess batch of raw uint8 images for MobileNetV2."""
    return preprocess_input(raw_images.astype(np.float32))
