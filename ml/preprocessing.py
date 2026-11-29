
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.model_selection import train_test_split


NUMERICAL_FEATURES = [
    "monthly_fee",
    "tenure_days",
    "auto_renewal",
    "watch_hours",
    "login_count",
    "days_since_last_login",
    "total_payments",
    "failed_payments"
]

CATEGORICAL_FEATURES = [
    "subscription_plan"
]

TARGET = "churn"


def load_dataset(file_path="data/processed/ott_churn_dataset.csv"):

    df = pd.read_csv(file_path)

    if df.empty:
        raise ValueError("Dataset is empty.")

    required_columns = (
        NUMERICAL_FEATURES
        + CATEGORICAL_FEATURES
        + [TARGET, "customer_id"]
    )

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df[TARGET].isnull().any():
        raise ValueError("Churn target contains missing values.")

    if not df[TARGET].isin([0, 1]).all():
        raise ValueError("Churn target must contain only 0 and 1.")

    return df


def build_preprocessor():

    numerical_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])

    categorical_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    return ColumnTransformer(
        transformers=[
            ("numerical", numerical_pipeline, NUMERICAL_FEATURES),
            ("categorical", categorical_pipeline, CATEGORICAL_FEATURES)
        ]
    )


def preprocess_data():

    df = load_dataset()

    X = df[NUMERICAL_FEATURES + CATEGORICAL_FEATURES]
    y = df[TARGET]

    # First split: 80% development, 20% final testing
    X_development, X_test, y_development, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=42,
            stratify=y
        )
    )

    # Second split: 60% training, 20% validation overall
    X_train, X_validation, y_train, y_validation = (
        train_test_split(
            X_development,
            y_development,
            test_size=0.25,
            random_state=42,
            stratify=y_development
        )
    )

    # Fit preprocessing only on training data
    preprocessor = build_preprocessor()

    X_train_processed = preprocessor.fit_transform(X_train)
    X_validation_processed = preprocessor.transform(X_validation)
    X_test_processed = preprocessor.transform(X_test)

    print("\nPreprocessing completed successfully!")

    print("Training records:", len(X_train))
    print("Validation records:", len(X_validation))
    print("Testing records:", len(X_test))

    print("Training features:", X_train_processed.shape[1])
    print("Validation features:", X_validation_processed.shape[1])
    print("Testing features:", X_test_processed.shape[1])

    return (
        X_train_processed,
        X_validation_processed,
        X_test_processed,
        y_train,
        y_validation,
        y_test,
        preprocessor
    )


if __name__ == "__main__":

    preprocess_data()
