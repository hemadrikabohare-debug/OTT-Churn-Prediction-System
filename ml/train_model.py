
import os
import joblib
import numpy as np

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    precision_recall_curve
)

from ml.preprocessing import preprocess_data


def find_best_threshold(model, X_validation, y_validation):

    probabilities = model.predict_proba(X_validation)[:, 1]

    precision, recall, thresholds = precision_recall_curve(
        y_validation,
        probabilities
    )

    f1_scores = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-10)
    )

    best_index = int(np.argmax(f1_scores))

    best_threshold = float(thresholds[best_index])

    return best_threshold


def evaluate_model(
    model,
    X,
    y,
    model_name,
    dataset_name,
    threshold=0.5
):

    probabilities = model.predict_proba(X)[:, 1]

    predictions = (
        probabilities >= threshold
    ).astype(int)

    metrics = {
        "Accuracy": accuracy_score(y, predictions),
        "Precision": precision_score(
            y, predictions, zero_division=0
        ),
        "Recall": recall_score(
            y, predictions, zero_division=0
        ),
        "F1 Score": f1_score(
            y, predictions, zero_division=0
        ),
        "ROC-AUC": roc_auc_score(y, probabilities),
        "PR-AUC": average_precision_score(y, probabilities)
    }

    print(f"\n{'=' * 45}")
    print(f"{model_name} - {dataset_name} Results")
    print("=" * 45)

    print(f"Classification Threshold: {threshold:.4f}")

    for metric, value in metrics.items():
        print(f"{metric}: {value:.4f}")

    matrix = confusion_matrix(
        y,
        predictions,
        labels=[0, 1]
    )

    tn, fp, fn, tp = matrix.ravel()

    print("\nConfusion Matrix:")
    print("                 Predicted")
    print("                 0       1")
    print(f"Actual 0       {tn:4d}    {fp:4d}")
    print(f"Actual 1       {fn:4d}    {tp:4d}")

    print("\nClassification Report:")

    print(classification_report(
        y,
        predictions,
        zero_division=0
    ))

    return metrics


def train_models():

    print("Preparing training, validation and testing data...")

    (
        X_train,
        X_validation,
        X_test,
        y_train,
        y_validation,
        y_test,
        preprocessor
    ) = preprocess_data()

    # Model 1: Logistic Regression
    logistic_model = LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=42
    )

    print("\nTraining Logistic Regression...")

    logistic_model.fit(X_train, y_train)

    logistic_threshold = find_best_threshold(
        logistic_model,
        X_validation,
        y_validation
    )

    logistic_validation_metrics = evaluate_model(
        logistic_model,
        X_validation,
        y_validation,
        "Logistic Regression",
        "Validation",
        logistic_threshold
    )

    # Model 2: Random Forest
    random_forest_model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=5,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    )

    print("\nTraining Random Forest...")

    random_forest_model.fit(X_train, y_train)

    random_forest_threshold = find_best_threshold(
        random_forest_model,
        X_validation,
        y_validation
    )

    random_forest_validation_metrics = evaluate_model(
        random_forest_model,
        X_validation,
        y_validation,
        "Random Forest",
        "Validation",
        random_forest_threshold
    )

    # Select the model using validation F1-score
    if (
        random_forest_validation_metrics["F1 Score"]
        >= logistic_validation_metrics["F1 Score"]
    ):
        best_model = random_forest_model
        best_name = "Random Forest"
        best_threshold = random_forest_threshold
        best_validation_metrics = random_forest_validation_metrics

    else:
        best_model = logistic_model
        best_name = "Logistic Regression"
        best_threshold = logistic_threshold
        best_validation_metrics = logistic_validation_metrics

    print("\n" + "=" * 45)
    print("MODEL SELECTED USING VALIDATION DATA")
    print("=" * 45)

    print("Selected Model:", best_name)
    print("Selected Threshold:", round(best_threshold, 4))
    print(
        "Validation F1 Score:",
        round(best_validation_metrics["F1 Score"], 4)
    )

    # Final evaluation using untouched test data
    print("\nEvaluating selected model on final test data...")

    test_metrics = evaluate_model(
        best_model,
        X_test,
        y_test,
        best_name,
        "Final Test",
        best_threshold
    )

    # Save model, preprocessor and selected threshold
    os.makedirs("models", exist_ok=True)

    model_data = {
        "model": best_model,
        "preprocessor": preprocessor,
        "model_name": best_name,
        "classification_threshold": best_threshold,
        "validation_metrics": best_validation_metrics,
        "metrics": test_metrics
    }

    model_path = "models/ott_churn_model.joblib"

    joblib.dump(model_data, model_path)

    print("\n" + "=" * 45)
    print("MODEL TRAINING COMPLETED")
    print("=" * 45)

    print("Best Model:", best_name)
    print("Classification Threshold:", round(best_threshold, 4))
    print(
        "Validation F1 Score:",
        round(best_validation_metrics["F1 Score"], 4)
    )
    print(
        "Final Test F1 Score:",
        round(test_metrics["F1 Score"], 4)
    )

    print("Model saved at:", model_path)


if __name__ == "__main__":
    train_models()
