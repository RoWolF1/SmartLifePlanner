import json
import time
import hashlib
import joblib
import sklearn
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator


ROOT = Path(__file__).resolve().parents[1]

BASE_MODEL_PATH = (
    ROOT / "models/intent_v22/model.joblib"
)

TRAIN_PATH = (
    ROOT / "data/processed/intent_v22/train.csv"
)

CALIBRATION_PATH = (
    ROOT / "data/processed/intent_v22/validation.csv"
)

MODEL_DIR = ROOT / "models/intent_calibrated"

REPORT_DIR = ROOT / "reports/intent_calibration"

OUTPUT_MODEL = MODEL_DIR / "model.joblib"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

REPORT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def main():

    print("=" * 65)
    print("SMARTLIFEPLANNER - INTENT CALIBRATION")
    print("=" * 65)

    # ==========================================
    # 1. LOAD ORIGINAL MODEL
    # ==========================================

    base_hash = sha256_file(BASE_MODEL_PATH)

    base_model = joblib.load(BASE_MODEL_PATH)

    classes = np.asarray(base_model.classes_)

    assert len(classes) == 20

    assert hasattr(
        base_model,
        "decision_function"
    )

    print("[PASS] Original model loaded")

    print("Classes:", len(classes))

    print("Scikit-learn:", sklearn.__version__)

    # ==========================================
    # 2. LOAD CALIBRATION DATA
    # ==========================================

    train = pd.read_csv(
        TRAIN_PATH,
        encoding="utf-8-sig",
        keep_default_na=False
    )

    calibration = pd.read_csv(
        CALIBRATION_PATH,
        encoding="utf-8-sig",
        keep_default_na=False
    )

    assert len(train) == 4200

    assert len(calibration) == 900

    assert set(calibration["intent"]) == set(classes)

    assert calibration["intent"].value_counts().eq(45).all()

    assert calibration["text"].str.strip().ne("").all()

    print("[PASS] Calibration dataset loaded")

    print("Calibration samples:", len(calibration))

    # ==========================================
    # 3. CHECK DATA LEAKAGE
    # ==========================================

    from app.hybrid.text_preprocessing import (
        normalize_text,
        remove_vietnamese_accents
    )

    train_texts = set(
        train["text"].map(normalize_text)
    )

    calibration_texts = set(
        calibration["text"].map(normalize_text)
    )

    text_overlap = (
        train_texts & calibration_texts
    )

    family_overlap = (
        set(train["family_id"])
        & set(calibration["family_id"])
    )

    accent_overlap = (
        set(train["text"].map(remove_vietnamese_accents))
        & set(
            calibration["text"].map(
                remove_vietnamese_accents
            )
        )
    )

    assert len(text_overlap) == 0

    assert len(family_overlap) == 0

    assert len(accent_overlap) == 0

    print("[PASS] No normalized text overlap")

    print("[PASS] No family overlap")

    print("[PASS] No accent-free overlap")

    X_cal = calibration["text"].tolist()

    y_cal = calibration["intent"].tolist()

    # ==========================================
    # 4. FREEZE ORIGINAL CLASSIFIER
    # ==========================================

    scores_before = np.asarray(
        base_model.decision_function(X_cal)
    ).copy()

    frozen_model = FrozenEstimator(
        base_model
    )

    print("[PASS] Base classifier frozen")

    # ==========================================
    # 5. FIT SIGMOID CALIBRATION
    # ==========================================

    calibrated_model = CalibratedClassifierCV(
        estimator=frozen_model,
        method="sigmoid",
        ensemble=False
    )

    print("\nTraining sigmoid calibration...")

    start = time.perf_counter()

    calibrated_model.fit(
        X_cal,
        y_cal
    )

    training_time = (
        time.perf_counter() - start
    )

    print("[PASS] Calibration training completed")

    print(
        f"Training time: {training_time:.4f} seconds"
    )

    # ==========================================
    # 6. VERIFY BASE MODEL UNCHANGED
    # ==========================================

    scores_after = np.asarray(
        base_model.decision_function(X_cal)
    )

    np.testing.assert_allclose(
        scores_before,
        scores_after,
        rtol=0,
        atol=0
    )

    assert sha256_file(BASE_MODEL_PATH) == base_hash

    print("[PASS] Original classifier unchanged")

    # ==========================================
    # 7. VERIFY PROBABILITY OUTPUT
    # ==========================================

    probabilities = calibrated_model.predict_proba(
        X_cal
    )

    assert probabilities.shape == (900, 20)

    assert np.isfinite(probabilities).all()

    assert (probabilities >= 0).all()

    assert (probabilities <= 1).all()

    assert np.allclose(
        probabilities.sum(axis=1),
        1.0,
        atol=1e-8
    )

    assert np.array_equal(
        calibrated_model.classes_,
        classes
    )

    print("[PASS] Probability shape: (900, 20)")

    print("[PASS] All probabilities in [0, 1]")

    print("[PASS] Probability sums equal 1")

    # ==========================================
    # 8. SAVE CALIBRATED MODEL
    # ==========================================

    joblib.dump(
        calibrated_model,
        OUTPUT_MODEL
    )

    reloaded_model = joblib.load(
        OUTPUT_MODEL
    )

    reloaded_probabilities = (
        reloaded_model.predict_proba(X_cal)
    )

    np.testing.assert_allclose(
        probabilities,
        reloaded_probabilities,
        rtol=0,
        atol=1e-12
    )

    print("[PASS] Model saved and reloaded")

    # ==========================================
    # 9. EXPORT TRAINING REPORT
    # ==========================================

    report = {

        "model_version": "intent-v2.2-calibrated-v1.0",

        "base_model": "intent-v2.2",

        "base_algorithm": "LinearSVC",

        "calibration_method": "sigmoid",

        "calibration_algorithm": "Platt Scaling",

        "scikit_learn_version": sklearn.__version__,

        "base_model_frozen": True,

        "base_model_unchanged": True,

        "base_model_retrained": False,

        "base_training_samples": len(train),

        "calibration_samples": len(calibration),

        "intent_classes": len(classes),

        "samples_per_intent": 45,

        "classes": classes.tolist(),

        "text_overlap": len(text_overlap),

        "family_overlap": len(family_overlap),

        "accent_free_overlap": len(accent_overlap),

        "training_time_seconds": training_time,

        "probability_shape": list(probabilities.shape),

        "probability_range_valid": True,

        "probability_sum_valid": True,

        "serialization_test_passed": True,

        "base_model_sha256": base_hash,

        "calibration_dataset_sha256": (
            sha256_file(CALIBRATION_PATH)
        ),

        "calibrated_model_sha256": (
            sha256_file(OUTPUT_MODEL)
        ),

        "model_size_bytes": (
            OUTPUT_MODEL.stat().st_size
        ),

        "development_used_for_calibration": False,

        "test_used_for_calibration": False,

        "final_dataset_used": False,

        "calibration_dataset_previously_used_for_model_selection": True,

        "calibration_quality_evaluated": False,

        "threshold_optimized": False,

        "independent_final_test": False,

        "integration_ready": False
    }

    report_path = (
        REPORT_DIR / "calibration_training_report.json"
    )

    report_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)

    print("CALIBRATION TRAINING COMPLETED")

    print("=" * 65)

    print("Base model: Intent v2.2")

    print("Method: Sigmoid Calibration")

    print("Samples: 900")

    print("Classes: 20")

    print("Original model unchanged: True")

    print("Saved model:", OUTPUT_MODEL)

    print("Saved report:", report_path)

    print("\n[PENDING] Calibration quality evaluation")

    print("[PENDING] Confidence threshold optimization")

    print("[PENDING] Unknown detection")

    print("[PENDING] Multi-intent routing")


if __name__ == "__main__":

    main()