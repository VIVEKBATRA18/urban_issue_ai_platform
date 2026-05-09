# Urban Issue AI Platform - ML System Analysis & Root Cause Report

## EXECUTIVE SUMMARY

The model's class confusion (garbage/waterlogging misclassified as road damage) stems from **9 critical architectural and data issues**:

1. **Synthetic Dataset Only** - No real images; system generates 20 synthetic patterns per class
2. **Insufficient CNN Training** - Only 2 epochs with batch size 8 (severely underfitting)
3. **Highest-Confidence Ensemble Flaw** - Winner-take-all logic fails when all models are wrong
4. **No Class Imbalance Handling** - Road damage may dominate due to training data bias
5. **Weak Confidence Calibration** - No thresholds; always predicts something even when uncertain
6. **Poor Feature Extraction** - Pre-trained MobileNetV2 features may not generalize to urban issues
7. **No Per-Class Metrics** - Cannot identify which classes are problematic
8. **Inconsistent Preprocessing** - No augmentation; no robustness to real-world variations
9. **Feature Extractor Frozen** - Cannot adapt to task-specific features

---

## PHASE 1 - COMPLETE ML PIPELINE ANALYSIS

### 1.1 Prediction Pipeline Flow

```
User Image (bytes)
    ↓
[read_image] → PIL Image (RGB)
    ↓
[preprocess_for_models] → MobileNetV2-preprocessed array (1, 224, 224, 3)
    ↓
Parallel Prediction:
    ├─ CNN Model
    │   ├─ MobileNetV2 Base (frozen)
    │   ├─ Dense(128, relu) + Dropout(0.3)
    │   ├─ Dense(3, softmax)
    │   └─ Returns: class_idx, confidence
    │
    ├─ Feature Extractor (MobileNetV2)
    │   └─ Returns: (1280,) embedding
    │       ↓
    │   ├─ Random Forest on embedding
    │   ├─ SVM on embedding  
    │   ├─ Logistic Regression on embedding
    │   └─ Each returns: class_idx, confidence
    │
    └─ Ensemble: max(confidence) wins
        └─ Final Prediction
```

### 1.2 Current Ensemble Logic (FLAWED)

**File**: `app/main.py` lines 101-104

```python
top_model = max(confidence, key=confidence.get)
final_prediction = predictions[top_model]
```

**Problem**: This selects the model with the highest confidence score, but:
- If all models are confidently WRONG, it picks the wrongest one
- No consensus voting
- No threshold checking
- All models equally weighted (CNN and classical equally important)

### 1.3 Training Pipeline

**File**: `app/models/loader.py`

```python
raw_images, labels = load_dataset()  # Loads images
x_train_raw, x_val_raw, y_train, y_val = train_test_split(
    raw_images, labels, test_size=0.2, random_state=42, stratify=labels
)
```

**Good**: Stratified split ensures balanced validation set.

**Problem**: The 80/20 split is applied to **synthetic data only**.

### 1.4 Dataset Loading (CRITICAL ISSUE)

**File**: `app/utils/dataset.py` lines 30-49

```python
def ensure_dataset(min_images_per_class: int = 20) -> None:
    """Ensure dataset directories exist and contain minimal sample images."""
    for class_id, class_dir in DATA_CLASS_DIRS.items():
        class_dir.mkdir(parents=True, exist_ok=True)
        existing = list(class_dir.glob("*.jpg"))
        missing = max(0, min_images_per_class - len(existing))
        for idx in range(missing):
            # ⚠️ GENERATES SYNTHETIC IMAGES IF REAL ONES MISSING!
            sample = _generate_sample_image(class_id=class_id, seed=1000 + class_id * 100 + idx)
            sample.save(class_dir / f"sample_{idx:03d}.jpg", format="JPEG")
```

**Dataset Assumption**: System assumes real images exist in `data/road_damage/`, `data/garbage/`, `data/water_logging/`

**Reality**: Most likely only synthetic images exist!

### 1.5 Synthetic Image Patterns (Lines 9-23)

```python
# Road Damage: Gray lines on dark background
if class_id == 0:
    for _ in range(8):
        x1, y1 = random_pos
        x2, y2 = x1 + offset
        draw.line((x1, y1, x2, y2), fill=(120, 120, 120), width=2)  # Gray lines

# Garbage: Green circles on dark background  
elif class_id == 1:
    for _ in range(9):
        x, y = random_pos
        r = random_radius
        draw.ellipse((x-r, y-r, x+r, y+r), fill=(90, 140, 80))  # Green circles

# Water Logging: Blue rectangles
else:
    for _ in range(6):
        y = random_y
        draw.rectangle((0, y, 224, y+offset), fill=(30, 80, 170))  # Blue rectangles
```

**Critical Analysis**:
- Patterns are **too distinct** (gray lines vs green circles vs blue rects)
- Model learns COLOR more than CONTENT
- Real images have color variation, occlusion, multiple objects
- Model will FAIL on real images

---

## PHASE 2 - ROOT CAUSE ANALYSIS

### Root Cause #1: Synthetic Dataset Overfitting

**Symptom**: Road damage dominates predictions

**Why**: 
- Synthetic road damage (gray lines) might be the easiest pattern to learn
- Gray color is neutral → appears in many random configurations
- Lines naturally occur in backgrounds too
- Model learned gray-line-detection, not road-damage-detection

**Evidence**: 
- `dataset.py` auto-generates synthetic images
- Only 20 samples per class default
- Patterns are too simple/artificial

### Root Cause #2: CNN Undertrained

**File**: `app/models/cnn_model.py` line 46

```python
cnn_model.fit(x_train, y_train, epochs=2, batch_size=8, verbose=0)
```

**Issues**:
- **2 epochs**: Barely any learning. Modern models need 20-100+ epochs
- **Batch size 8**: Noisy gradients, unstable training
- **No validation monitoring**: No early stopping
- **No data augmentation**: Model sees same 16 training images repeatedly
- **No callbacks**: No learning rate scheduling

**Impact**: 
- Model doesn't converge to good solution
- Classical models trained on weak CNN features

### Root Cause #3: Highest-Confidence Ensemble (Winner-Take-All)

**File**: `app/main.py` lines 101-104

**Analysis**:
- CNN: confidence 0.45, class=Road Damage
- RF: confidence 0.43, class=Garbage
- SVM: confidence 0.42, class=Water Logging
- LR: confidence 0.41, class=Garbage

**Current Logic**: Picks CNN because 0.45 is max
**Problem**: All confidences are low! This is an uncertain prediction, not confident.

**Better Approach**:
- If max confidence < 0.50: reject as uncertain
- If majority voting disagrees: flag for review
- Use confidence AVERAGING not max

### Root Cause #4: Feature Extractor is Frozen

**File**: `app/models/cnn_model.py` line 13

```python
model.trainable = False  # ← FROZEN!
```

**Problem**:
- MobileNetV2 trained on ImageNet (generic objects)
- Urban issues have different visual patterns
- Frozen weights cannot adapt
- Features may not be task-relevant

**Example**:
- ImageNet features detect: dogs, cars, buildings (generic)
- Urban features need: cracks, debris, water pooling (specific)

### Root Cause #5: No Class Imbalance Handling

**Analysis**:
- If training data has 100 road damage, 10 garbage, 10 water logging:
- Model learns to always predict road damage (90% accuracy!)
- But misses minority classes

**Current Code**: No class weights, no oversampling, no undersampling

### Root Cause #6: Confidence Calibration Absent

**Problem**:
- Model always returns a prediction
- Even when all 4 models have < 40% confidence
- Should indicate uncertainty instead

**Example**:
```
Predictions: [Road Damage (0.32), Garbage (0.35), Water Logging (0.33)]
Current System: "Water Logging" with 0.35 confidence
Better System: "UNCERTAIN - No class confidence > 0.50"
```

### Root Cause #7: No Per-Class Evaluation

**Current Metrics** (`app/utils/metrics.py`):
- Overall accuracy
- Weighted precision/recall/F1

**Missing**:
- Per-class accuracy (does garbage get 80% but road damage gets 45%?)
- False positive rate per class (how often garbage misclassified as road damage?)
- Per-class confusion matrix analysis

### Root Cause #8: Preprocessing Not Robust

**File**: `app/utils/image_preprocessing.py`

```python
def preprocess_for_models(image: Image.Image) -> np.ndarray:
    resized = image.resize(IMAGE_SIZE)  # ← Distorts aspect ratio!
    image_array = np.asarray(resized, dtype=np.float32)
    image_array = preprocess_input(image_array)  # MobileNetV2 normalization
    cnn_input = np.expand_dims(image_array, axis=0)
    return cnn_input
```

**Issues**:
- **No augmentation**: Same preprocessing every time
- **Fixed size**: Resizing to (224,224) distorts aspect ratio
- **No robustness**: Brightness variations, noise, rotation not handled
- **No normalization consistency**: Different lighting conditions → different inputs

---

## PHASE 3 - ENSEMBLE LOGIC REDESIGN

### Current (Broken) Logic
```python
predictions = {CNN, RF, SVM, LR}
confidence = {0.45, 0.43, 0.42, 0.41}
final = predictions[argmax(confidence)] = Road Damage
```

### Problem: Confidence values are close! This is not a clear decision!

### Proposed Solutions

#### Solution 1: Confidence-Weighted Soft Voting (RECOMMENDED)

**Concept**: 
```python
final_pred = argmax(sum(confidence[i] * one_hot(predictions[i])))
```

**Example**:
- CNN: Road Damage (0.45), Garbage (0.35), Water (0.20)
- RF: Garbage (0.43), Road Damage (0.40), Water (0.17)
- SVM: Water (0.42), Garbage (0.38), Road Damage (0.20)
- LR: Garbage (0.41), Water (0.35), Road Damage (0.24)

**Weighted Vote**:
- Road Damage: 0.45 + 0.40 + 0.20 + 0.24 = 1.29
- Garbage: 0.35 + 0.43 + 0.38 + 0.41 = 1.57  ← WINS
- Water: 0.20 + 0.17 + 0.42 + 0.35 = 1.14

**Advantage**: Considers all models' opinions weighted by confidence

#### Solution 2: CNN-Priority + Classical Consensus

**Concept**:
```python
if cnn_confidence > 0.60:
    return cnn_prediction
elif majority(rf, svm, lr) == same_class:
    return majority_class
else:
    return uncertain
```

**Advantage**: CNN is stronger (trained directly), classical agree on consensus

#### Solution 3: Confidence Averaging + Threshold

**Concept**:
```python
avg_conf = mean(confidence.values())
if avg_conf < 0.50:
    return uncertain
return argmax(ensemble_predictions)
```

**Advantage**: Rejects low-confidence predictions

### RECOMMENDED ENSEMBLE STRATEGY

Combine Solutions 1 + 3:

```python
# Soft voting with confidence weighting
ensemble_scores = {
    'Road Damage': 0,
    'Garbage': 0,
    'Water Logging': 0
}
total_confidence = 0

for model_name, pred_class in predictions.items():
    conf = confidence[model_name]
    ensemble_scores[pred_class] += conf
    total_confidence += conf

avg_confidence = total_confidence / 4
final_class = max(ensemble_scores, key=ensemble_scores.get)
ensemble_conf = ensemble_scores[final_class] / total_confidence

# CONFIDENCE THRESHOLD
if avg_confidence < 0.50 or ensemble_conf < 0.35:
    return {
        'final_prediction': 'UNCERTAIN',
        'reason': f'Low confidence: avg={avg_confidence:.2f}, ensemble={ensemble_conf:.2f}',
        'predictions': predictions,
        'confidence': confidence
    }

return {
    'final_prediction': final_class,
    'confidence': round(ensemble_conf, 4),
    'ensemble_confidence': round(avg_confidence, 4),
    'predictions': predictions,
    'confidence': confidence
}
```

---

## PHASE 4 - CONFIDENCE IMPROVEMENT

### Current Problem: System Always Predicts

Even when:
- All confidences are 0.25 (random guessing!)
- Models disagree completely
- Image is blurry/invalid

### Proposed Confidence Improvement

1. **Minimum Confidence Threshold**: 0.40 (reject below this)
2. **Ensemble Confidence Calculation**: Use soft voting score
3. **Uncertainty Flag**: Return special "UNCERTAIN" response
4. **Model Agreement Check**: Flag if CNN vs Classical disagree

### Implementation Strategy

```python
# Calculate metrics
avg_confidence = np.mean(list(confidence.values()))
ensemble_conf = soft_voting_score
cnn_class = predictions['cnn']
classical_consensus = majority([predictions['rf'], predictions['svm'], predictions['lr']])
agreement = (cnn_class == classical_consensus)

# Decision thresholds
MINIMUM_CONFIDENCE = 0.45
MINIMUM_ENSEMBLE_CONF = 0.35
REQUIRE_AGREEMENT = False  # Can relax if needed

# Apply thresholds
if avg_confidence < MINIMUM_CONFIDENCE:
    return uncertain_response('Low average confidence')

if ensemble_conf < MINIMUM_ENSEMBLE_CONF:
    return uncertain_response('Low ensemble confidence')

if not agreement and REQUIRE_AGREEMENT:
    return uncertain_response('Model disagreement')

return confident_prediction
```

---

## PHASE 5 - DATASET & TRAINING IMPROVEMENTS

### 5.1 Real Dataset Collection

**CRITICAL**: Replace synthetic data!

**Steps**:
1. Collect 200-500 real images per class from:
   - Google Images
   - Kaggle datasets
   - City gov databases
   - User uploads in app

2. Manual labeling/verification
3. Remove poor quality images
4. Store in `data/road_damage/`, `data/garbage/`, `data/water_logging/`

### 5.2 Data Augmentation Strategy

**Current**: None (same images every epoch)

**Proposed Augmentation Pipeline**:

```python
# Rotation: ±15 degrees (don't flip - orientation matters)
# Brightness: ±20% (outdoor lighting variation)
# Contrast: ±20% (shadow/bright spots)
# Blur: Gaussian blur (camera focus variation)
# Noise: Gaussian noise ±5% (sensor noise)
NO horizontal/vertical flip (changes semantic meaning)
```

### 5.3 Class Balancing Strategy

**Issue**: Likely class imbalance

**Solutions**:
1. **Weighted Classes**:
   ```python
   class_weights = {
       0: 1.0,  # Road Damage
       1: weight_garbage,  # If minority
       2: weight_water     # If minority
   }
   # Use in training
   ```

2. **Oversampling Minority Classes**:
   ```python
   # Duplicate garbage/water images until balanced
   ```

3. **Focal Loss** (emphasizes hard examples):
   ```python
   # Better than categorical crossentropy for imbalanced data
   ```

### 5.4 Training Improvements

**Current CNN Training** (2 epochs, batch_size=8) → **INSUFFICIENT**

**Proposed CNN Training**:

```python
# Epochs: 50-100 (until validation plateaus)
# Batch size: 32 (better gradient estimates)
# Augmentation: Applied during training
# Early stopping: Stop if val_loss doesn't improve for 10 epochs
# Learning rate: Start 0.001, decay by 0.5 every 15 epochs
# Monitor: Validation accuracy per class
```

### 5.5 Separating Garbage vs Road Damage

**Key Differences**:
- **Garbage**: discrete objects, multiple colors, random shapes
- **Road Damage**: continuous patterns, gray/dark colors, line/crack patterns

**Augmentation Focus**:
- Emphasis color diversity in garbage
- Emphasis on linear patterns in road damage

**Feature Focus**:
- Road damage: look for edges/cracks
- Garbage: look for object shapes/boundaries

---

## PHASE 6 - PREPROCESSING IMPROVEMENTS

### Current Preprocessing (Lines 18-28)

```python
def preprocess_for_models(image: Image.Image) -> np.ndarray:
    resized = image.resize(IMAGE_SIZE)  # ← Distorts aspect ratio
    image_array = np.asarray(resized, dtype=np.float32)
    image_array = preprocess_input(image_array)  # MobileNetV2
    cnn_input = np.expand_dims(image_array, axis=0)
    return cnn_input
```

### Issues

1. **Aspect Ratio Distortion**: 
   - 16:9 image squeezed to 1:1 square
   - Visual patterns stretched
   - Features distorted

2. **No Color Normalization**:
   - Different lighting conditions
   - Phone camera variations
   - No consistency

3. **No Robustness**:
   - Noise not handled
   - Blur not handled
   - Rotation not handled

### Proposed Improvements

```python
def preprocess_for_models_improved(image: Image.Image) -> np.ndarray:
    """
    Robust preprocessing with aspect ratio preservation.
    """
    # 1. Preserve aspect ratio with padding
    img_width, img_height = image.size
    aspect_ratio = img_width / img_height
    
    if aspect_ratio > 1:  # Wider than tall
        new_width = IMAGE_SIZE[0]
        new_height = int(IMAGE_SIZE[0] / aspect_ratio)
    else:  # Taller than wide
        new_height = IMAGE_SIZE[1]
        new_width = int(IMAGE_SIZE[1] * aspect_ratio)
    
    # Resize to fit
    image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    # Create canvas and paste
    canvas = Image.new('RGB', IMAGE_SIZE, color=(127, 127, 127))
    paste_x = (IMAGE_SIZE[0] - new_width) // 2
    paste_y = (IMAGE_SIZE[1] - new_height) // 2
    canvas.paste(image, (paste_x, paste_y))
    
    # 2. Convert to array and normalize
    image_array = np.asarray(canvas, dtype=np.float32)
    
    # 3. Apply MobileNetV2 preprocessing
    image_array = preprocess_input(image_array)
    
    # 4. Add batch dimension
    cnn_input = np.expand_dims(image_array, axis=0)
    
    return cnn_input
```

### Augmentation During Training

```python
from tensorflow.keras.preprocessing.image import ImageDataGenerator

train_augmentation = ImageDataGenerator(
    rotation_range=15,
    brightness_range=[0.8, 1.2],
    contrast_range=[0.8, 1.2],
    gaussian_noise_std=0.05,
    width_shift_range=0.1,
    height_shift_range=0.1,
    zoom_range=0.1,
    # NO: horizontal_flip=True, vertical_flip=True
)
```

---

## PHASE 7 - EVALUATION IMPROVEMENTS

### Current Metrics (`metrics.py`)

```python
def _score(y_true, y_pred):
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, average="weighted"),
        "recall": recall_score(y_true, y_pred, average="weighted"),
        "f1_score": f1_score(y_true, y_pred, average="weighted"),
    }
```

**Problem**: Weighted averages hide per-class issues!

### Proposed Improved Metrics

```python
def compute_per_class_metrics(y_true, y_pred):
    """Compute per-class precision, recall, F1-score."""
    metrics = {}
    
    for class_id, class_name in CLASS_LABELS.items():
        y_true_binary = (y_true == class_id).astype(int)
        y_pred_binary = (y_pred == class_id).astype(int)
        
        metrics[class_name] = {
            "accuracy": accuracy_score(y_true_binary, y_pred_binary),
            "precision": precision_score(y_true_binary, y_pred_binary),
            "recall": recall_score(y_true_binary, y_pred_binary),
            "f1_score": f1_score(y_true_binary, y_pred_binary),
            "support": np.sum(y_true_binary)
        }
    
    return metrics
```

### Confusion Matrix Analysis

**What to look for**:

```
                    Predicted
                  Road  Garbage  Water
Actual Road        30     5       2     ← Road damage recall = 30/37 = 81%
       Garbage      8    20       3     ← Garbage recall = 20/31 = 65%
       Water        4     2      28     ← Water recall = 28/34 = 82%

Road→Garbage: 5 cases (false positives for garbage)
Garbage→Road: 8 cases (false negatives for garbage)
```

**Analysis**: If garbage being misclassified as road damage → feature extraction is weak for garbage

---

## PHASE 8 - PRODUCTION CODE FIXES

(See separate implementation files)

---

## PHASE 9 - DEMO & VIVA READINESS

### For College Project Presentation:

1. **Show Real Data**: Use actual images from data directories
2. **Show Confidence Metrics**: Display per-class metrics
3. **Show Confusion Matrix**: Explain class confusions
4. **Show Ensemble Logic**: Explain why combining models is better
5. **Show Uncertainty Handling**: Demonstrate low-confidence rejection

### Key Talking Points:

- "We use ensemble learning (CNN + 3 classical models) for robustness"
- "We implemented confidence thresholds to reject uncertain predictions"
- "We analyzed per-class confusion matrix to improve weak classes"
- "We use data augmentation and class balancing for robustness"
- "We use soft voting instead of winner-take-all"

---

## SUMMARY OF ROOT CAUSES

| Root Cause | Impact | Severity |
|-----------|--------|----------|
| Synthetic dataset only | Complete domain mismatch | CRITICAL |
| CNN trained 2 epochs only | Severely underfitted model | CRITICAL |
| Winner-take-all ensemble | Picks wrongest model | HIGH |
| No confidence thresholds | Always predicts even when uncertain | HIGH |
| Frozen feature extractor | Cannot adapt to task | HIGH |
| No class imbalance handling | Biased toward majority class | HIGH |
| No per-class evaluation | Cannot identify problem classes | MEDIUM |
| Aspect ratio distortion | Visual features damaged | MEDIUM |
| No data augmentation | Overfitting to training images | MEDIUM |

