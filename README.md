
# OTT Customer Churn Prediction and Retention Management System

An AI-based customer churn prediction and retention management system designed to help an OTT platform identify customers who are likely to discontinue their subscriptions and support data-driven retention decisions.

## 1. Project Overview

Customer churn is a major challenge for subscription-based OTT platforms. Losing subscribers can affect revenue and long-term business growth.

This project uses machine learning to estimate customer churn probability based on subscription details, viewing behaviour, login activity, and payment history.

The system provides an admin dashboard to monitor customers, generate churn predictions, analyze customer behaviour, and record retention activities.

**Note:** This project uses a synthetically generated dataset of 5,000 customers for academic and demonstration purposes. It does not use real OTT company customer data.

## 2. Key Features

- **Admin Authentication:** Secure administrator login with bcrypt password hashing.
- **Dashboard:** Overview of total customers, active subscribers, churn statistics, and prediction risk.
- **Customer Management:** View, search, and manage customer records.
- **Data Management:** Upload, validate, clean, and inspect customer datasets.
- **Churn Prediction:** Predict customer churn probability using a trained machine learning model.
- **Churn Analytics:** Visualize churn distribution, subscription plan analysis, customer behaviour, and prediction history.
- **Retention Management:** Record retention activities, customer responses, and subscription outcomes.
- **Reports:** Generate and download individual reports in CSV format.

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Database | MySQL |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Data Visualization | Plotly |
| Model Storage | Joblib |
| Authentication | bcrypt |

## 4. Machine Learning

The system compares two classification algorithms:

- Logistic Regression
- Random Forest Classifier

### Input Features

- Subscription plan
- Monthly subscription fee
- Customer tenure
- Auto-renewal status
- Viewing hours
- Login count
- Days since last login
- Total payments
- Failed payments

The selected model is evaluated using a separate test dataset.

### Model Performance

**Selected Model: Logistic Regression**

| Evaluation Metric | Test Result |
|---|---:|
| Accuracy | 67.20% |
| Precision | 39.78% |
| Recall | 57.71% |
| F1 Score | 47.10% |
| ROC-AUC | 0.6960 |
| PR-AUC | 0.4578 |

The classification threshold was selected using validation data to optimize the F1 score.

These results are based on synthetic data and should not be interpreted as real-world OTT churn prediction performance.

## 5. Project Structure

```text
OTT-Churn-Prediction-System/
│
├── app.py
├── create_admin.py
├── requirements.txt
├── README.md
│
├── database/
│   ├── db_connection.py
│   ├── customer_repository.py
│   └── prediction_repository.py
│
├── ml/
│   ├── predict.py
│   ├── prepare_dataset.py
│   ├── preprocessing.py
│   └── train_model.py
│
├── data/
│   └── generate_dataset.py
│
├── pages/
│   ├── 1_Dashboard.py
│   ├── 2_Customer_Management.py
│   ├── 3_Data_Management.py
│   ├── 4_Churn_Prediction.py
│   ├── 5_Churn_Analytics.py
│   ├── 6_Retention_Records.py
│   └── 7_Reports.py
│
├── utils/
│   ├── auth.py
│   └── validation.py
│
├── test_connection.py
├── test_customer_data.py
└── test_model_metrics.py
```

## 6. Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/hemadrikabohare-debug/OTT-Churn-Prediction-System.git
```

```bash
cd OTT-Churn-Prediction-System
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure MySQL

- Install and start MySQL Server.
- Create a database named `ott_churn_db`.
- Configure the required database tables.
- Create a `.env` file in the project root with your database credentials.

Example `.env` configuration:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=ott_churn_db
```

**Security:** Never upload your actual `.env` file or database credentials to GitHub.

### Step 5: Prepare the Dataset and Train the Model

After configuring the database and populating the required customer and activity data, run:

```bash
python -m ml.prepare_dataset
python -m ml.preprocessing
python -m ml.train_model
```

The trained model is saved locally for prediction.

### Step 6: Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal, usually:

http://localhost:8501

## 7. Project Workflow

1. Administrator logs into the application.
2. Customer information is retrieved from MySQL.
3. Customer behaviour and subscription data are prepared.
4. Machine learning models are trained and evaluated.
5. The administrator generates customer churn predictions.
6. Customers are analyzed according to their churn risk.
7. Retention activities and customer responses are recorded.
8. Reports and analytics support business decisions.

## 8. Limitations

- The dataset is synthetic and intended for academic demonstration.
- Model performance may differ when applied to real OTT customer data.
- Retention activities are recorded manually; the system does not automatically contact customers or distribute discounts.
- Recorded retention outcomes do not establish that a particular action caused a customer to renew.

## 9. Future Enhancements

- Evaluate the model using real-world OTT customer datasets.
- Improve model performance through feature engineering and model tuning.
- Introduce automated retention campaign integration.
- Add more advanced customer behaviour analysis.

## 10. Author

**Hemadrika Bohare**

GitHub: [@hemadrikabohare-debug](https://github.com/hemadrikabohare-debug)

Project Repository: [OTT-Churn-Prediction-System](https://github.com/hemadrikabohare-debug/OTT-Churn-Prediction-System)

---

*Developed as an academic machine learning project focused on customer churn prediction and retention decision support.*
