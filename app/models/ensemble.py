"""
IMPROVED ENSEMBLE LOGIC with Confidence-Weighted Soft Voting and Uncertainty Handling
This replaces the broken "highest-confidence wins" approach.
"""

from typing import Dict, Optional
import numpy as np


# ============================================================================
# CONFIDENCE-WEIGHTED SOFT VOTING ENSEMBLE
# ============================================================================

def compute_ensemble_prediction(
    predictions: Dict[str, str],
    confidence: Dict[str, float],
    class_labels: Dict[int, str],
    min_avg_confidence: float = 0.45,
    min_ensemble_confidence: float = 0.35,
) -> Dict[str, object]:
    """
    Compute final prediction using confidence-weighted soft voting.
    
    Args:
        predictions: {"cnn": "Road Damage", "random_forest": "Garbage", ...}
        confidence: {"cnn": 0.45, "random_forest": 0.43, ...}
        class_labels: {0: "Road Damage", 1: "Garbage", 2: "Water Logging"}
        min_avg_confidence: Reject if average confidence below this
        min_ensemble_confidence: Reject if ensemble confidence below this
    
    Returns:
        Dict with final_prediction, confidence, and uncertainty info
    
    Algorithm:
        1. Compute weighted vote: sum(confidence[i] * one_hot(predictions[i]))
        2. Normalize by sum of confidences
        3. Check confidence thresholds
        4. Return prediction or UNCERTAIN
    """
    
    # Step 1: Convert string predictions to class indices
    class_name_to_id = {name: idx for idx, name in class_labels.items()}
    pred_indices = {
        model: class_name_to_id[pred_class]
        for model, pred_class in predictions.items()
    }
    
    # Step 2: Compute confidence-weighted soft votes
    # ensemble_scores[class_id] = sum of confidences predicting that class
    num_classes = len(class_labels)
    ensemble_scores = np.zeros(num_classes)
    total_confidence = 0.0
    
    for model_name, pred_class_id in pred_indices.items():
        conf = confidence[model_name]
        ensemble_scores[pred_class_id] += conf
        total_confidence += conf
    
    # Step 3: Normalize by total confidence
    avg_confidence = total_confidence / len(confidence)
    ensemble_scores_normalized = ensemble_scores / total_confidence if total_confidence > 0 else ensemble_scores
    
    # Step 4: Get winner class and its confidence
    winner_class_id = int(np.argmax(ensemble_scores_normalized))
    ensemble_confidence = float(ensemble_scores_normalized[winner_class_id])
    winner_class_name = class_labels[winner_class_id]
    
    # Step 5: Check confidence thresholds
    if avg_confidence < min_avg_confidence:
        return {
            "final_prediction": "UNCERTAIN",
            "status": "LOW_AVERAGE_CONFIDENCE",
            "reason": f"Average confidence {avg_confidence:.3f} below minimum {min_avg_confidence}",
            "metrics": {
                "average_confidence": round(avg_confidence, 4),
                "ensemble_confidence": round(ensemble_confidence, 4),
            },
            "model_predictions": predictions,
            "model_confidence": confidence,
        }
    
    if ensemble_confidence < min_ensemble_confidence:
        return {
            "final_prediction": "UNCERTAIN",
            "status": "LOW_ENSEMBLE_CONFIDENCE",
            "reason": f"Ensemble confidence {ensemble_confidence:.3f} below minimum {min_ensemble_confidence}",
            "metrics": {
                "average_confidence": round(avg_confidence, 4),
                "ensemble_confidence": round(ensemble_confidence, 4),
            },
            "model_predictions": predictions,
            "model_confidence": confidence,
        }
    
    # Step 6: Check model agreement
    ensemble_prediction = winner_class_name
    cnn_prediction = predictions["cnn"]
    classical_predictions = [
        predictions.get("random_forest", ""),
        predictions.get("svm", ""),
        predictions.get("logistic_regression", ""),
    ]
    
    # Count votes for ensemble prediction
    votes_for_ensemble = sum(1 for p in [cnn_prediction] + classical_predictions if p == ensemble_prediction)
    agreement_ratio = votes_for_ensemble / 4.0
    
    # Step 7: Return confident prediction
    return {
        "final_prediction": ensemble_prediction,
        "status": "CONFIDENT",
        "metrics": {
            "average_confidence": round(avg_confidence, 4),
            "ensemble_confidence": round(ensemble_confidence, 4),
            "model_agreement_ratio": round(agreement_ratio, 4),
            "models_agreeing": votes_for_ensemble,
        },
        "model_predictions": predictions,
        "model_confidence": confidence,
    }


# ============================================================================
# ALTERNATIVE: CNN-PRIORITY WITH CLASSICAL CONSENSUS
# ============================================================================

def compute_ensemble_prediction_cnn_priority(
    predictions: Dict[str, str],
    confidence: Dict[str, float],
    class_labels: Dict[int, str],
    cnn_confidence_threshold: float = 0.60,
    min_avg_confidence: float = 0.40,
) -> Dict[str, object]:
    """
    Use CNN as primary predictor, use classical models as consensus check.
    
    Strategy:
        1. If CNN confidence > threshold, trust CNN
        2. Else if classical models agree, use consensus
        3. Else UNCERTAIN
    """
    
    cnn_pred = predictions["cnn"]
    cnn_conf = confidence["cnn"]
    
    # Strategy 1: High CNN confidence
    if cnn_conf > cnn_confidence_threshold:
        return {
            "final_prediction": cnn_pred,
            "status": "CNN_CONFIDENT",
            "reason": f"CNN confidence {cnn_conf:.3f} exceeds threshold {cnn_confidence_threshold}",
            "metrics": {
                "cnn_confidence": round(cnn_conf, 4),
            },
            "model_predictions": predictions,
            "model_confidence": confidence,
        }
    
    # Strategy 2: Check classical consensus
    classical_preds = [
        predictions.get("random_forest", ""),
        predictions.get("svm", ""),
        predictions.get("logistic_regression", ""),
    ]
    
    # Do classical models agree with each other?
    if len(set(classical_preds)) == 1:  # All agree
        consensus_pred = classical_preds[0]
        classical_conf = np.mean([
            confidence.get("random_forest", 0),
            confidence.get("svm", 0),
            confidence.get("logistic_regression", 0),
        ])
        
        if classical_conf > min_avg_confidence:
            return {
                "final_prediction": consensus_pred,
                "status": "CLASSICAL_CONSENSUS",
                "reason": "Classical models in strong consensus",
                "metrics": {
                    "classical_consensus_confidence": round(classical_conf, 4),
                    "cnn_confidence": round(cnn_conf, 4),
                },
                "model_predictions": predictions,
                "model_confidence": confidence,
            }
    
    # Strategy 3: Uncertain
    avg_confidence = np.mean(list(confidence.values()))
    return {
        "final_prediction": "UNCERTAIN",
        "status": "NO_CONSENSUS",
        "reason": "CNN and classical models disagree and confidence is low",
        "metrics": {
            "average_confidence": round(avg_confidence, 4),
            "cnn_confidence": round(cnn_conf, 4),
        },
        "model_predictions": predictions,
        "model_confidence": confidence,
    }


# ============================================================================
# HELPER: ANALYZE MODEL PREDICTIONS
# ============================================================================

def analyze_ensemble_predictions(
    predictions: Dict[str, str],
    confidence: Dict[str, float],
) -> Dict[str, object]:
    """
    Analyze and explain ensemble predictions for debugging.
    
    Returns:
        Dict with analysis metrics
    """
    
    all_preds = list(predictions.values())
    
    # Check agreement
    unique_predictions = set(all_preds)
    agreement = len(unique_predictions) == 1
    
    # Check confidence spread
    confs = list(confidence.values())
    conf_mean = np.mean(confs)
    conf_std = np.std(confs)
    conf_range = max(confs) - min(confs)
    
    # Most/least confident models
    most_confident_model = max(confidence, key=confidence.get)
    least_confident_model = min(confidence, key=confidence.get)
    
    return {
        "agreement": agreement,
        "unique_predictions": len(unique_predictions),
        "confidence_stats": {
            "mean": round(conf_mean, 4),
            "std": round(conf_std, 4),
            "range": round(conf_range, 4),
            "min": round(min(confs), 4),
            "max": round(max(confs), 4),
        },
        "most_confident": {
            "model": most_confident_model,
            "confidence": round(confidence[most_confident_model], 4),
            "prediction": predictions[most_confident_model],
        },
        "least_confident": {
            "model": least_confident_model,
            "confidence": round(confidence[least_confident_model], 4),
            "prediction": predictions[least_confident_model],
        },
    }
