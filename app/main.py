from contextlib import asynccontextmanager
import logging
import time
from typing import Dict

from pydantic import BaseModel, EmailStr
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.models.classical_models import predict_classical
from app.models.cnn_model import predict_cnn
from app.models.ensemble import compute_ensemble_prediction, analyze_ensemble_predictions
from app.models.loader import ModelRegistry, load_all_models
from app.utils.confusion_matrix import compute_confusion_matrices, get_confusion_matrices
from app.utils.constants import CLASS_LABELS, DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD
from app.utils.auth import create_admin_token, verify_admin_token
from app.utils.image_preprocessing import preprocess_for_models, read_image
from app.utils.metrics_improved import compute_metrics, get_metrics, get_model_comparison

MODEL_REGISTRY: ModelRegistry | None = None
logger = logging.getLogger("urban_issue_backend")
logging.basicConfig(level=logging.INFO)


class AdminLoginPayload(BaseModel):
    email: EmailStr
    password: str


class AdminVerifyPayload(BaseModel):
    token: str


@asynccontextmanager
async def lifespan(_: FastAPI):
    global MODEL_REGISTRY
    MODEL_REGISTRY = load_all_models()
    compute_metrics(MODEL_REGISTRY)
    compute_confusion_matrices(MODEL_REGISTRY)
    yield


app = FastAPI(
    title="Urban Issue Detection Backend",
    description="FastAPI service for multi-model image inference.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/predict")
async def predict(image: UploadFile = File(...)) -> Dict[str, object]:
    if MODEL_REGISTRY is None:
        raise HTTPException(status_code=503, detail="Models are not ready yet.")

    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image.")

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")

    try:
        request_start = time.perf_counter()
        logger.info("Prediction request received: %s", image.filename)
        pil_image = read_image(image_bytes)
        cnn_input = preprocess_for_models(pil_image)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {exc}") from exc

    try:
        # Get predictions from all models
        cnn_idx, cnn_conf = predict_cnn(MODEL_REGISTRY.cnn, cnn_input)
        embedding_input = MODEL_REGISTRY.feature_extractor.predict(cnn_input, verbose=0)
        rf_idx, rf_conf = predict_classical(MODEL_REGISTRY.random_forest, embedding_input)
        svm_idx, svm_conf = predict_classical(MODEL_REGISTRY.svm, embedding_input)
        lr_idx, lr_conf = predict_classical(MODEL_REGISTRY.logistic_regression, embedding_input)
    except Exception as exc:
        logger.exception("Prediction pipeline failed")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc

    # Map to class names
    predictions = {
        "cnn": CLASS_LABELS[cnn_idx],
        "random_forest": CLASS_LABELS[rf_idx],
        "svm": CLASS_LABELS[svm_idx],
        "logistic_regression": CLASS_LABELS[lr_idx],
    }
    confidence = {
        "cnn": round(cnn_conf, 4),
        "random_forest": round(rf_conf, 4),
        "svm": round(svm_conf, 4),
        "logistic_regression": round(lr_conf, 4),
    }

    # IMPROVED ENSEMBLE LOGIC: Confidence-weighted soft voting
    ensemble_result = compute_ensemble_prediction(
        predictions=predictions,
        confidence=confidence,
        class_labels=CLASS_LABELS,
        min_avg_confidence=0.45,  # Reject if average < 45%
        min_ensemble_confidence=0.35,  # Reject if ensemble < 35%
    )

    # Analyze predictions for debugging
    analysis = analyze_ensemble_predictions(predictions, confidence)

    elapsed_ms = (time.perf_counter() - request_start) * 1000
    logger.info(
        "Prediction completed in %.2f ms. Status: %s. Final: %s",
        elapsed_ms,
        ensemble_result.get("status", "UNKNOWN"),
        ensemble_result.get("final_prediction", "N/A"),
    )

    # Return comprehensive result
    return {
        "final_prediction": ensemble_result["final_prediction"],
        "status": ensemble_result["status"],
        "reason": ensemble_result.get("reason", ""),
        "metrics": ensemble_result.get("metrics", {}),
        "model_predictions": predictions,
        "model_confidence": confidence,
        "predictions": predictions,
        "confidence": confidence,
        "analysis": analysis,
        "processing_time_ms": round(elapsed_ms, 2),
    }


@app.get("/metrics")
def metrics() -> Dict[str, object]:
    """Get detailed metrics including per-class analysis and confusion matrices."""
    return get_metrics()


@app.get("/model-comparison")
def model_comparison() -> Dict[str, object]:
    """Get quick model comparison for debugging."""
    return get_model_comparison()


@app.get("/confusion-matrix")
def confusion_matrix_endpoint() -> Dict[str, object]:
    return get_confusion_matrices()


@app.post("/admin/login")
def admin_login(payload: AdminLoginPayload) -> Dict[str, str]:
    if payload.email.lower() != DEFAULT_ADMIN_EMAIL.lower() or payload.password != DEFAULT_ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Invalid admin credentials.")

    token = create_admin_token(payload.email.lower())
    return {"token": token, "email": payload.email.lower(), "role": "SUPER_ADMIN"}


@app.post("/admin/verify")
def admin_verify(payload: AdminVerifyPayload) -> Dict[str, object]:
    return verify_admin_token(payload.token)
