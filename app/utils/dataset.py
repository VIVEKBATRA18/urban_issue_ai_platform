from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageDraw

from app.utils.constants import DATA_CLASS_DIRS, IMAGE_SIZE


def _generate_sample_image(class_id: int, seed: int) -> Image.Image:
    """Create deterministic prototype images when no dataset exists."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", IMAGE_SIZE, color=(30, 30, 30))
    draw = ImageDraw.Draw(img)

    if class_id == 0:  # Road damage
        for _ in range(8):
            x1, y1 = int(rng.integers(0, 220)), int(rng.integers(0, 220))
            x2, y2 = x1 + int(rng.integers(10, 50)), y1 + int(rng.integers(2, 8))
            draw.line((x1, y1, x2, y2), fill=(120, 120, 120), width=2)
    elif class_id == 1:  # Garbage
        for _ in range(9):
            x, y = int(rng.integers(20, 200)), int(rng.integers(20, 200))
            r = int(rng.integers(6, 18))
            draw.ellipse((x - r, y - r, x + r, y + r), fill=(90, 140, 80))
    else:  # Water logging
        for _ in range(6):
            y = int(rng.integers(40, 200))
            draw.rectangle((0, y, 224, y + int(rng.integers(8, 20))), fill=(30, 80, 170))

    noise = rng.integers(0, 20, size=(IMAGE_SIZE[1], IMAGE_SIZE[0], 3), dtype=np.uint8)
    noisy = np.clip(np.asarray(img, dtype=np.uint8) + noise, 0, 255)
    return Image.fromarray(noisy)


def ensure_dataset(min_images_per_class: int = 20) -> None:
    """Ensure dataset directories exist and contain minimal sample images."""
    for class_id, class_dir in DATA_CLASS_DIRS.items():
        class_dir.mkdir(parents=True, exist_ok=True)
        existing = list(class_dir.glob("*.jpg"))
        missing = max(0, min_images_per_class - len(existing))
        for idx in range(missing):
            sample = _generate_sample_image(class_id=class_id, seed=1000 + class_id * 100 + idx)
            sample.save(class_dir / f"sample_{idx:03d}.jpg", format="JPEG")


def load_dataset() -> Tuple[np.ndarray, np.ndarray]:
    """
    Load dataset from data/<class_name> folders.
    Returns raw uint8 images shaped (N, 224, 224, 3) and integer labels.
    """
    ensure_dataset()

    images = []
    labels = []
    for class_id, class_dir in DATA_CLASS_DIRS.items():
        image_paths = sorted(class_dir.glob("*.jpg")) + sorted(class_dir.glob("*.png"))
        for path in image_paths:
            img = Image.open(path).convert("RGB").resize(IMAGE_SIZE)
            images.append(np.asarray(img, dtype=np.uint8))
            labels.append(class_id)

    if not images:
        raise ValueError("Dataset is empty. Please provide images under data/ folders.")

    return np.stack(images), np.asarray(labels, dtype=np.int32)
