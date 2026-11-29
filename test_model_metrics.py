
import joblib

model_data = joblib.load("models/ott_churn_model.joblib")

print("Model Name:", model_data["model_name"])
print("Classification Threshold:", model_data["classification_threshold"])

print("\nValidation Metrics:")
for metric, value in model_data["validation_metrics"].items():
    print(f"{metric}: {value:.4f}")

print("\nFinal Test Metrics:")
for metric, value in model_data["metrics"].items():
    print(f"{metric}: {value:.4f}")
