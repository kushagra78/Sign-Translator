"""
Train and evaluate the SignBridge AI Random Forest gesture classification model.

Usage:
    python ml/train_model.py
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".mpl_cache"))

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

ML_DIR = Path(__file__).resolve().parent
DATASET_CSV = ML_DIR / "dataset" / "asl_landmarks_dataset.csv"
MODEL_OUT = ML_DIR / "gesture_model.pkl"
META_OUT = ML_DIR / "model_metadata.json"
CM_PNG_ML = ML_DIR / "confusion_matrix.png"
CM_PNG_DOCS = ML_DIR.parent.parent / "documentation" / "screenshots" / "confusion_matrix.png"

FEATURE_COLUMNS = [f"{axis}{i}" for i in range(21) for axis in ("x", "y")]


def train_and_evaluate(
    dataset_path: Path = DATASET_CSV,
    model_out: Path = MODEL_OUT,
    meta_out: Path = META_OUT,
) -> dict:
    if not dataset_path.exists():
        raise FileNotFoundError(
            f"Dataset CSV not found at {dataset_path}. Run 'python ml/prepare_dataset.py' first."
        )

    df = pd.read_csv(dataset_path)
    X = df[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
    y = df["label"].astype(str).to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=220,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=1,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)

    acc = float(accuracy_score(y_test, y_pred))
    prec_macro = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_test, y_pred, average="macro", zero_division=0))

    prec_weighted = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
    rec_weighted = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
    f1_weighted = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))

    report_dict = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
    classes = list(clf.classes_)

    # Save confusion matrix visualization
    cm = confusion_matrix(y_test, y_pred, labels=classes)
    fig, ax = plt.subplots(figsize=(14, 12))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(
        xticks=np.arange(len(classes)),
        yticks=np.arange(len(classes)),
        xticklabels=classes,
        yticklabels=classes,
        title=f"SignBridge AI Confusion Matrix (Test Accuracy: {acc * 100:.2f}%)",
        ylabel="True ASL Sign",
        xlabel="Predicted ASL Sign",
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor", fontsize=8)
    plt.setp(ax.get_yticklabels(), fontsize=8)
    fig.tight_layout()
    CM_PNG_DOCS.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(CM_PNG_ML, dpi=180)
    fig.savefig(CM_PNG_DOCS, dpi=180)
    plt.close(fig)

    bundle = {
        "model": clf,
        "classes": classes,
        "feature_columns": FEATURE_COLUMNS,
        "normalization": "wrist_relative_max_abs",
    }
    joblib.dump(bundle, model_out, compress=3)

    per_class = {
        cls: {
            "precision": round(float(report_dict[cls]["precision"]), 4),
            "recall": round(float(report_dict[cls]["recall"]), 4),
            "f1_score": round(float(report_dict[cls]["f1-score"]), 4),
            "support": int(report_dict[cls]["support"]),
        }
        for cls in classes
        if cls in report_dict
    }

    metadata = {
        "model_name": "RandomForestClassifier (Scikit-learn)",
        "n_estimators": 220,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_samples": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "num_classes": len(classes),
        "classes": classes,
        "feature_count": len(FEATURE_COLUMNS),
        "model_file_size_mb": round(model_out.stat().st_size / (1024 * 1024), 2),
        "metrics": {
            "accuracy": round(acc, 4),
            "precision_macro": round(prec_macro, 4),
            "recall_macro": round(rec_macro, 4),
            "f1_macro": round(f1_macro, 4),
            "precision_weighted": round(prec_weighted, 4),
            "recall_weighted": round(rec_weighted, 4),
            "f1_weighted": round(f1_weighted, 4),
        },
        "per_class_metrics": per_class,
    }
    meta_out.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print("=== SignBridge AI Model Evaluation ===")
    print(f"Samples: {len(df)} (Train: {len(X_train)}, Test: {len(X_test)}) across {len(classes)} classes")
    print(f"Accuracy          : {acc * 100:.2f}%")
    print(f"Precision (Macro) : {prec_macro * 100:.2f}%")
    print(f"Recall (Macro)    : {rec_macro * 100:.2f}%")
    print(f"F1-Score (Macro)  : {f1_macro * 100:.2f}%")
    print(f"Saved Joblib model to {model_out} ({metadata['model_file_size_mb']} MB)")
    return metadata


if __name__ == "__main__":
    train_and_evaluate()
