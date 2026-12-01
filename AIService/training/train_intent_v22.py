import json
import time
import hashlib
from pathlib import Path

import joblib
import pandas as pd
import numpy as np

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC

from sklearn.model_selection import (
    GridSearchCV,
    StratifiedGroupKFold,
)

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
)

from app.hybrid.text_preprocessing import (
    normalize_text,
    remove_vietnamese_accents,
)


ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / "data/processed/intent_v22"
MODELS = ROOT / "models/intent_v22"
REPORTS = ROOT / "reports/intent_v22"

SEED = 42
N_SPLITS = 5


def build_features():

    return FeatureUnion([

        (
            "word_tfidf",
            TfidfVectorizer(
                analyzer="word",
                ngram_range=(1, 2),
                preprocessor=normalize_text,
                min_df=1,
                sublinear_tf=True,
            ),
        ),

        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(2, 5),
                preprocessor=normalize_text,
                min_df=1,
                sublinear_tf=True,
            ),
        ),

        (
            "accent_free_tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(2, 5),
                preprocessor=remove_vietnamese_accents,
                min_df=1,
                sublinear_tf=True,
            ),
        ),

    ])


def calculate_metrics(y_true, y_pred):

    return {
        "accuracy": float(
            accuracy_score(y_true, y_pred)
        ),
        "precision_macro": float(
            precision_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
        "recall_macro": float(
            recall_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
        "f1_macro": float(
            f1_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
    }


def main():

    MODELS.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORTS.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 60)
    print("INTENT V2.2 - FEATURE FUSION TRAINING")
    print("=" * 60)

    train = pd.read_csv(
        DATA / "train.csv",
        encoding="utf-8-sig",
    )

    val = pd.read_csv(
        DATA / "validation.csv",
        encoding="utf-8-sig",
    )

    assert len(train) == 4200
    assert len(val) == 900

    assert train["intent"].nunique() == 20
    assert val["intent"].nunique() == 20

    assert train["family_id"].nunique() == 280
    assert val["family_id"].nunique() == 60

    assert not (
        set(train["family_id"])
        & set(val["family_id"])
    )

    assert not (
        set(train["text"].map(normalize_text))
        & set(val["text"].map(normalize_text))
    )

    X_train = train["text"]
    y_train = train["intent"]

    X_val = val["text"]
    y_val = val["intent"]

    groups = train["family_id"]

    print(f"Training samples: {len(train)}")
    print(f"Validation samples: {len(val)}")
    print(f"Training families: {groups.nunique()}")
    print("[PASS] No train-validation overlap")

    # 1. Build model pipeline

    pipeline = Pipeline([
        (
            "features",
            build_features(),
        ),
        (
            "classifier",
            LinearSVC(
                class_weight="balanced",
                random_state=SEED,
                max_iter=10000,
            ),
        ),
    ])

    # 2. Hyperparameter search space

    feature_weights = []

    for word_weight in [0.5, 1.0]:

        for accent_weight in [0.5, 1.0]:

            feature_weights.append({
                "word_tfidf": word_weight,
                "char_tfidf": 1.0,
                "accent_free_tfidf": accent_weight,
            })

    param_grid = {
        "classifier__C": [
            0.1,
            1.0,
            5.0,
            10.0,
        ],
        "features__transformer_weights": (
            feature_weights
        ),
    }

    # 3. Group-aware cross-validation

    cv = StratifiedGroupKFold(
        n_splits=N_SPLITS,
        shuffle=True,
        random_state=SEED,
    )

    folds = list(
        cv.split(
            X_train,
            y_train,
            groups,
        )
    )

    fold_report = []

    for index, (train_idx, val_idx) in enumerate(
        folds, start=1
    ):

        train_groups = set(
            groups.iloc[train_idx]
        )

        val_groups = set(
            groups.iloc[val_idx]
        )

        assert not (
            train_groups & val_groups
        )

        assert (
            y_train.iloc[train_idx].nunique()
            == 20
        )

        assert (
            y_train.iloc[val_idx].nunique()
            == 20
        )

        fold_report.append({
            "fold": index,
            "train_samples": len(train_idx),
            "validation_samples": len(val_idx),
            "train_families": len(train_groups),
            "validation_families": len(val_groups),
            "family_overlap": 0,
        })

        print(
            f"[PASS] Fold {index}: "
            f"{len(train_idx)} train | "
            f"{len(val_idx)} validation"
        )

    # 4. Grid search

    grid = GridSearchCV(
        estimator=pipeline,
        param_grid=param_grid,
        scoring="f1_macro",
        cv=folds,
        n_jobs=4,
        verbose=2,
        refit=True,
        return_train_score=True,
        error_score="raise",
    )

    print("\nStarting Grid Search...")
    print("Configurations: 16")
    print("Cross-validation folds: 5")
    print("Total CV fits: 80")

    start = time.perf_counter()

    grid.fit(
        X_train,
        y_train,
        groups=groups,
    )

    training_seconds = (
        time.perf_counter() - start
    )

    best_model = grid.best_estimator_

    # 5. Evaluate training and validation

    train_pred = best_model.predict(X_train)

    val_pred = best_model.predict(X_val)

    train_metrics = calculate_metrics(
        y_train,
        train_pred,
    )

    val_metrics = calculate_metrics(
        y_val,
        val_pred,
    )

    val_report = classification_report(
        y_val,
        val_pred,
        output_dict=True,
        zero_division=0,
    )

    # 6. Export model

    model_path = MODELS / "model.joblib"

    joblib.dump(
        best_model,
        model_path,
    )

    # 7. Export grid search results

    cv_results = pd.DataFrame(
        grid.cv_results_
    ).sort_values(
        "rank_test_score"
    )

    cv_results.to_csv(
        REPORTS / "grid_search_results.csv",
        index=False,
        encoding="utf-8-sig",
    )

    pd.DataFrame(val_report).T.to_csv(
        REPORTS / "validation_classification_report.csv",
        encoding="utf-8-sig",
    )

    # 8. Export validation predictions

    val_output = val.copy()

    val_output["predicted_intent"] = val_pred

    val_output["correct"] = (
        val_output["intent"]
        == val_output["predicted_intent"]
    )

    val_output.to_csv(
        REPORTS / "validation_predictions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    val_output[
        ~val_output["correct"]
    ].to_csv(
        REPORTS / "validation_errors.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # 9. Save training report

    report = {
        "model_version": "intent-v2.2",
        "model_type": "LinearSVM",
        "dataset_source": "intent-v2.1",
        "random_seed": SEED,
        "train_samples": len(train),
        "validation_samples": len(val),
        "train_families": 280,
        "validation_families": 60,
        "total_intents": 20,
        "feature_fusion": [
            "word_tfidf",
            "char_tfidf",
            "accent_free_tfidf",
        ],
        "cross_validation": {
            "method": "StratifiedGroupKFold",
            "n_splits": N_SPLITS,
            "group_column": "family_id",
            "folds": fold_report,
        },
        "grid_search": {
            "configurations": len(cv_results),
            "total_cv_fits": (
                len(cv_results) * N_SPLITS
            ),
            "best_params": grid.best_params_,
            "best_cv_f1_macro": float(
                grid.best_score_
            ),
            "best_cv_std": float(
                grid.cv_results_[
                    "std_test_score"
                ][grid.best_index_]
            ),
        },
        "training_seconds": training_seconds,
        "train_metrics": train_metrics,
        "validation_metrics": val_metrics,
        "test_used_for_training": False,
        "benchmark_used_for_training": False,
        "benchmark_errors_informed_design": True,
        "model_sha256": hashlib.sha256(
            model_path.read_bytes()
        ).hexdigest(),
    }

    with (
        REPORTS / "training_report.json"
    ).open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4,
        )

    # 10. Print final results

    print("\n" + "=" * 60)
    print("GRID SEARCH RESULTS")
    print("=" * 60)

    print("Best parameters:")

    print(
        json.dumps(
            grid.best_params_,
            indent=4,
        )
    )

    print(
        f"Best CV F1: "
        f"{grid.best_score_:.2%}"
    )

    print(
        f"CV standard deviation: "
        f"{report['grid_search']['best_cv_std']:.4f}"
    )

    print("\nTRAINING METRICS")

    for key, value in train_metrics.items():

        print(f"{key}: {value:.2%}")

    print("\nVALIDATION METRICS")

    for key, value in val_metrics.items():

        print(f"{key}: {value:.2%}")

    print("\nVALIDATION CLASSIFICATION REPORT")

    print(
        classification_report(
            y_val,
            val_pred,
            zero_division=0,
        )
    )

    print(
        f"Training time: "
        f"{training_seconds:.2f} seconds"
    )

    print(f"Model saved: {model_path}")
    print(f"Reports saved: {REPORTS}")

    print("=" * 60)
    print("INTENT V2.2 TRAINING COMPLETED")


if __name__ == "__main__":
    main()