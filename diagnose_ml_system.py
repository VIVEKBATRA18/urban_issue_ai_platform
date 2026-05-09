#!/usr/bin/env python
"""
ML System Diagnostic Tool
Run this to identify issues with your current models and get actionable recommendations.
"""

import sys
import os
import warnings
warnings.filterwarnings("ignore")

# Add project to path
sys.path.insert(0, os.path.dirname(__file__))

def diagnose_dataset():
    """Check dataset status and quality."""
    print("\n" + "="*70)
    print("DATASET DIAGNOSTIC")
    print("="*70)
    
    try:
        from pathlib import Path
        from app.utils.constants import DATA_CLASS_DIRS, CLASS_LABELS
        
        for class_id, class_dir in DATA_CLASS_DIRS.items():
            class_name = CLASS_LABELS[class_id]
            images = list(class_dir.glob("*.*"))
            real_images = [img for img in images if not img.name.startswith("sample_")]
            
            print(f"\n{class_name}:")
            print(f"  Total images: {len(images)}")
            print(f"  Real images: {len(real_images)}")
            print(f"  Synthetic images: {len(images) - len(real_images)}")
            
            if len(real_images) == 0:
                print(f"  ⚠️  WARNING: No real images! Model will fail on real data.")
            elif len(real_images) < 50:
                print(f"  ⚠️  WARNING: Very few real images ({len(real_images)} < 50). Model may be weak.")
            elif len(real_images) < 100:
                print(f"  ⚠️  INFO: Moderate dataset ({len(real_images)} images). Could be better.")
            else:
                print(f"  ✅ GOOD: Decent dataset size.")
                
    except Exception as e:
        print(f"❌ Error checking dataset: {e}")


def diagnose_models():
    """Check if models are trained."""
    print("\n" + "="*70)
    print("MODEL STATUS DIAGNOSTIC")
    print("="*70)
    
    try:
        from pathlib import Path
        from app.utils.constants import CNN_WEIGHTS_PATH, RF_MODEL_PATH, SVM_MODEL_PATH, LR_MODEL_PATH
        
        models = {
            "CNN": CNN_WEIGHTS_PATH,
            "Random Forest": RF_MODEL_PATH,
            "SVM": SVM_MODEL_PATH,
            "Logistic Regression": LR_MODEL_PATH,
        }
        
        all_exist = True
        for model_name, model_path in models.items():
            exists = model_path.exists()
            size_mb = model_path.stat().st_size / (1024*1024) if exists else 0
            status = "✅" if exists else "❌"
            
            print(f"\n{status} {model_name}: {model_path.name}")
            if exists:
                print(f"   Size: {size_mb:.2f} MB")
            else:
                print(f"   ⚠️  Model not found! Will be trained on startup.")
                all_exist = False
        
        if all_exist:
            print("\n✅ All models exist and will be loaded from disk.")
        else:
            print("\n⚠️  Some models missing. They will be trained from scratch.")
            print("   Training time: ~30-60 seconds (depends on dataset size)")
            
    except Exception as e:
        print(f"❌ Error checking models: {e}")


def diagnose_preprocessing():
    """Check preprocessing pipeline."""
    print("\n" + "="*70)
    print("PREPROCESSING DIAGNOSTIC")
    print("="*70)
    
    try:
        from PIL import Image
        import numpy as np
        from app.utils.image_preprocessing import preprocess_for_models
        from app.utils.constants import IMAGE_SIZE
        
        # Create test image
        test_image = Image.new("RGB", (800, 600), color=(100, 150, 200))
        processed = preprocess_for_models(test_image)
        
        print(f"\nTest Image: 800x600 (4:3 aspect ratio)")
        print(f"Processed Shape: {processed.shape}")
        print(f"Expected Shape: (1, {IMAGE_SIZE[0]}, {IMAGE_SIZE[1]}, 3)")
        
        if processed.shape == (1, IMAGE_SIZE[0], IMAGE_SIZE[1], 3):
            print("✅ Preprocessing output shape correct")
        else:
            print("❌ Preprocessing output shape WRONG!")
        
        print(f"Value range: [{processed.min():.2f}, {processed.max():.2f}]")
        
        # Check for aspect ratio preservation
        # If we pad 800x600 to fit in 224x224, result should have gray (128) areas
        has_padding = (np.sum(processed == 128) > 100)
        if has_padding:
            print("✅ Aspect ratio preserved (padding detected)")
        else:
            print("⚠️  May be stretching aspect ratio (no padding detected)")
        
    except Exception as e:
        print(f"❌ Error testing preprocessing: {e}")


def diagnose_predictions():
    """Test prediction pipeline."""
    print("\n" + "="*70)
    print("PREDICTION PIPELINE DIAGNOSTIC")
    print("="*70)
    
    try:
        print("\nTrying to load models...")
        from app.models.loader import load_all_models
        from app.models.ensemble import compute_ensemble_prediction
        from app.utils.constants import CLASS_LABELS
        
        try:
            registry = load_all_models()
            print("✅ Models loaded successfully")
        except Exception as e:
            print(f"❌ Failed to load models: {e}")
            print("   This is expected if dataset is incomplete")
            return
        
        # Test ensemble logic
        test_predictions = {
            "cnn": "Road Damage",
            "random_forest": "Road Damage",
            "svm": "Garbage",
            "logistic_regression": "Road Damage",
        }
        test_confidence = {
            "cnn": 0.75,
            "random_forest": 0.65,
            "svm": 0.60,
            "logistic_regression": 0.70,
        }
        
        result = compute_ensemble_prediction(
            predictions=test_predictions,
            confidence=test_confidence,
            class_labels=CLASS_LABELS,
            min_avg_confidence=0.45,
            min_ensemble_confidence=0.35,
        )
        
        print("\nEnsemble Logic Test:")
        print(f"  Input predictions: {test_predictions}")
        print(f"  Input confidence: {test_confidence}")
        print(f"\nResult:")
        print(f"  Final prediction: {result['final_prediction']}")
        print(f"  Status: {result['status']}")
        print(f"  Metrics: {result['metrics']}")
        
        if result['status'] == 'CONFIDENT':
            print("✅ Ensemble logic works correctly")
        else:
            print(f"⚠️  Ensemble returned UNCERTAIN (threshold hit)")
        
    except Exception as e:
        print(f"❌ Error testing predictions: {e}")


def diagnose_metrics():
    """Check if improved metrics are available."""
    print("\n" + "="*70)
    print("METRICS DIAGNOSTIC")
    print("="*70)
    
    try:
        from app.utils.metrics_improved import get_metrics, get_model_comparison
        
        print("\nTrying to get metrics...")
        try:
            metrics = get_metrics()
            print("✅ Improved metrics available")
            
            # Check for per-class metrics
            if "cnn" in metrics and "per_class" in metrics["cnn"]:
                print("✅ Per-class metrics found")
                
                for model_name, model_metrics in metrics.items():
                    print(f"\n{model_name}:")
                    if "per_class" in model_metrics:
                        for class_name, class_metrics in model_metrics["per_class"].items():
                            f1 = class_metrics.get("f1_score", 0)
                            status = "✅" if f1 > 0.70 else "❌"
                            print(f"  {status} {class_name}: F1={f1:.3f}")
            else:
                print("⚠️  Per-class metrics not found")
                
        except Exception as e:
            print(f"⚠️  Metrics not available yet: {e}")
            print("   This is normal before first prediction")
        
        # Check model comparison
        try:
            comparison = get_model_comparison()
            print(f"\nBest Model: {comparison.get('best_model')} (accuracy: {comparison.get('best_accuracy', 0):.3f})")
            
            if comparison.get('problematic_classes'):
                print(f"⚠️  Problematic classes: {comparison['problematic_classes']}")
            else:
                print("✅ No problematic classes detected")
                
        except Exception as e:
            print(f"⚠️  Model comparison not available: {e}")
            
    except Exception as e:
        print(f"❌ Error checking metrics: {e}")


def main():
    """Run all diagnostics."""
    print("\n" + "="*70)
    print("URBAN ISSUE AI PLATFORM - ML SYSTEM DIAGNOSTIC")
    print("="*70)
    
    diagnose_dataset()
    diagnose_models()
    diagnose_preprocessing()
    diagnose_predictions()
    diagnose_metrics()
    
    print("\n" + "="*70)
    print("RECOMMENDATIONS")
    print("="*70)
    
    print("""
1. **Dataset Quality** (CRITICAL):
   - Check if real images exist in data/road_damage/, data/garbage/, data/water_logging/
   - If only synthetic images: Collect real images (100-500 per class)
   - Real data >>> synthetic data for model accuracy

2. **Model Training**:
   - Models should train on startup (first run takes ~1 min)
   - Check backend logs for training output
   - If training fails: Check TensorFlow installation

3. **Predictions**:
   - Test with sample images
   - Check if ensemble returns UNCERTAIN for ambiguous cases
   - Per-class metrics show which classes are problematic

4. **Next Steps**:
   - Verify models train successfully
   - Test with sample images
   - Check metrics for class-wise performance
   - Collect real dataset to improve accuracy

5. **For Viva**:
   - Show before/after metrics from /metrics endpoint
   - Explain per-class confusion from confusion matrix
   - Demonstrate uncertainty handling
   - Discuss what real data would improve
    """)
    
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
