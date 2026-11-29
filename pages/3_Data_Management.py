
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Data Management",
    page_icon="🗂️",
    layout="wide"
)

# Admin authentication
if not st.session_state.get("authenticated", False):
    st.warning("Please log in as an administrator.")
    st.stop()

st.title("🗂️ Data Management")
st.write("Upload, validate, clean and download customer datasets.")

st.divider()

# 1. CSV Upload
st.header("1. Upload Customer Dataset")

uploaded_file = st.file_uploader(
    "Choose a customer CSV file",
    type=["csv"],
    help="Upload a CSV file containing customer information."
)

if uploaded_file is None:
    st.info("Upload a CSV file to begin data validation.")
    st.stop()

# Read CSV
try:
    df = pd.read_csv(uploaded_file)
except Exception as error:
    st.error(f"Unable to read CSV file: {error}")
    st.stop()

if df.empty:
    st.error("The uploaded CSV file is empty.")
    st.stop()

# 2. Preview
st.divider()
st.header("2. Dataset Preview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Records", len(df))

with col2:
    st.metric("Total Columns", len(df.columns))

with col3:
    st.metric("Duplicate Rows", int(df.duplicated().sum()))

st.dataframe(df.head(20), use_container_width=True)

# 3. Validation
st.divider()
st.header("3. Data Validation")

missing = df.isnull().sum()

missing_report = pd.DataFrame({
    "Column": missing.index,
    "Missing Values": missing.values
})

st.subheader("Missing Value Report")
st.dataframe(missing_report, use_container_width=True)

duplicate_count = int(df.duplicated().sum())

st.write(f"**Duplicate rows detected:** {duplicate_count}")


# 3A. Advanced Data Validation
st.subheader("Invalid Data Detection")

required_columns = [
    "customer_id",
    "subscription_plan",
    "monthly_fee",
    "tenure_days",
    "auto_renewal",
    "watch_hours",
    "login_count",
    "days_since_last_login",
    "total_payments",
    "failed_payments",
    "churn"
]

missing_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_columns:
    st.error(f"Required columns missing: {missing_columns}")

else:
    invalid_records = {}

    numeric_columns = [
        "customer_id",
        "monthly_fee",
        "tenure_days",
        "watch_hours",
        "login_count",
        "days_since_last_login",
        "total_payments",
        "failed_payments"
    ]

    for col in numeric_columns:
        values = pd.to_numeric(df[col], errors="coerce")
        invalid_records[col] = int(
            (values.isna() | (values < 0)).sum()
        )

    invalid_records["subscription_plan"] = int(
        (~df["subscription_plan"].isin(
            ["Basic", "Standard", "Premium"]
        )).sum()
    )

    invalid_records["auto_renewal"] = int(
        (~df["auto_renewal"].isin([0, 1])).sum()
    )

    invalid_records["churn"] = int(
        (~df["churn"].isin([0, 1])).sum()
    )

    invalid_records["failed_payments"] = int(
        (
            pd.to_numeric(df["failed_payments"], errors="coerce")
            >
            pd.to_numeric(df["total_payments"], errors="coerce")
        ).sum()
    )

    invalid_report = pd.DataFrame({
        "Column": invalid_records.keys(),
        "Invalid Values": invalid_records.values()
    })

    st.dataframe(invalid_report, use_container_width=True)

    total_invalid = sum(invalid_records.values())

    if total_invalid == 0:
        st.success("No invalid values detected!")
    else:
        st.warning(
            f"Found {total_invalid} validation issues. "
            "Review the dataset before using it."
        )


# 4. Cleaning
st.divider()
st.header("4. Clean Dataset")

st.write(
    "Remove duplicate rows and handle missing values "
    "in the uploaded dataset."
)

if st.button("Clean Dataset", type="primary"):

    cleaned_df = df.copy()

    # Remove duplicate rows
    cleaned_df = cleaned_df.drop_duplicates()

    # Fill missing numeric values with median
    numeric_columns = cleaned_df.select_dtypes(
        include="number"
    ).columns

    for column in numeric_columns:
        if cleaned_df[column].isnull().any():
            median_value = cleaned_df[column].median()
            cleaned_df[column] = cleaned_df[column].fillna(
                median_value
            )

    # Fill missing text values with Unknown
    text_columns = cleaned_df.select_dtypes(
        include=["object", "string"]
    ).columns

    for column in text_columns:
        cleaned_df[column] = cleaned_df[column].fillna(
            "Unknown"
        )

    st.session_state["cleaned_dataset"] = cleaned_df

    st.success("Dataset cleaning completed successfully!")

# 5. Cleaned Dataset
if "cleaned_dataset" in st.session_state:

    cleaned_df = st.session_state["cleaned_dataset"]

    st.divider()
    st.header("5. Cleaned Dataset")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Original Records", len(df))

    with col2:
        st.metric("Cleaned Records", len(cleaned_df))

    with col3:
        st.metric(
            "Removed Duplicate Rows",
            len(df) - len(cleaned_df)
        )

    st.dataframe(cleaned_df, use_container_width=True)

    csv_data = cleaned_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "Download Cleaned CSV",
        data=csv_data,
        file_name="cleaned_customer_dataset.csv",
        mime="text/csv"
    )

st.divider()

st.caption(
    "Note: Cleaning is performed on the uploaded CSV only. "
    "Existing MySQL customer records are not modified."
)
