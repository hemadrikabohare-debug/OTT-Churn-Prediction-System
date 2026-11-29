
import os
import joblib
import pandas as pd


MODEL_PATH = "models/ott_churn_model.joblib"


def load_model():

    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            "Trained model not found. Run ml.train_model first."
        )

    model_data = joblib.load(MODEL_PATH)

    return (
        model_data["model"],
        model_data["preprocessor"],
        model_data["model_name"],
        model_data.get("classification_threshold", 0.5)
    )


def predict_customer(customer_data):

    required_features = [
        "monthly_fee",
        "tenure_days",
        "auto_renewal",
        "watch_hours",
        "login_count",
        "days_since_last_login",
        "total_payments",
        "failed_payments",
        "subscription_plan"
    ]

    missing_features = [
        feature for feature in required_features
        if feature not in customer_data
    ]

    if missing_features:
        raise ValueError(
            f"Missing customer features: {missing_features}"
        )

    customer_df = pd.DataFrame(
        [[customer_data[feature] for feature in required_features]],
        columns=required_features
    )

    model, preprocessor, model_name, threshold = load_model()

    processed_data = preprocessor.transform(customer_df)

    probability = model.predict_proba(processed_data)[0][1]

    # Binary churn prediction using optimized threshold
    predicted_churn = int(probability >= threshold)

    # Business risk categories
    if probability < 0.30:
        risk_level = "LOW"

    elif probability < 0.60:
        risk_level = "MEDIUM"

    else:
        risk_level = "HIGH"

    return {
        "churn_probability": round(float(probability), 4),
        "percentage": round(float(probability) * 100, 2),
        "predicted_churn": predicted_churn,
        "classification_threshold": round(float(threshold), 4),
        "risk_level": risk_level,
        "model_name": model_name
    }


if __name__ == "__main__":

    sample_customer = {
        "monthly_fee": 299,
        "tenure_days": 180,
        "auto_renewal": 1,
        "watch_hours": 12.5,
        "login_count": 8,
        "days_since_last_login": 10,
        "total_payments": 3,
        "failed_payments": 1,
        "subscription_plan": "Standard"
    }

    try:
        result = predict_customer(sample_customer)

        print("\nCustomer Churn Prediction")
        print("------------------------")
        print("Churn Probability:", result["percentage"], "%")
        print("Predicted Churn:", result["predicted_churn"])
        print(
            "Classification Threshold:",
            result["classification_threshold"]
        )
        print("Risk Level:", result["risk_level"])
        print("Model Used:", result["model_name"])

    except Exception as error:
        print("Prediction failed:", error)
