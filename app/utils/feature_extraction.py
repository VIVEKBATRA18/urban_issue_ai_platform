import numpy as np


def flatten_features(normalized_image_batch: np.ndarray) -> np.ndarray:
    """Convert (N, H, W, C) image batches into flat feature vectors."""
    return normalized_image_batch.reshape(normalized_image_batch.shape[0], -1)
