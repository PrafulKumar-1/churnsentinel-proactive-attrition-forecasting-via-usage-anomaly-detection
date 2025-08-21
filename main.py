import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns

# Generate synthetic customer usage data
np.random.seed(42)
n_customers = 1000
months = 12

data = {
    'customer_id': range(1, n_customers + 1),
    'contract_length': np.random.randint(1, 37, n_customers), # Contract length in months
    'monthly_usage_gb': np.random.randint(10, 100, n_customers), # Average monthly data usage
    'avg_monthly_charges': np.random.uniform(20, 100, n_customers), # Average monthly charges
    'customer_support_calls': np.random.randint(0, 5, n_customers), # Number of support calls
    'churned': np.random.choice([0, 1], n_customers, p=[0.9, 0.1]) # 10% churn rate
}

df = pd.DataFrame(data)

# Simulate monthly usage variations (anomalies for churned customers)
usage_data = {}
for customer_id in range(1, n_customers + 1):
    base_usage = df[df['customer_id'] == customer_id]['monthly_usage_gb'].values[0]
    usage = [base_usage + np.random.normal(0, 5) for _ in range(months)]
    if df[df['customer_id'] == customer_id]['churned'].values[0] == 1:
        # Introduce anomaly in the last few months for churned customers
        for i in range(months - 3, months):
            usage[i] += np.random.normal(20, 10) # Significant increase in usage
    usage_data[customer_id] = usage

usage_df = pd.DataFrame(usage_data).T
usage_df.index.name = 'customer_id'
usage_df = usage_df.reset_index()
df = pd.merge(df, usage_df, on='customer_id')

# Feature Engineering: Calculate usage change over time
for i in range(months - 1):
    df[f'usage_change_{i}_{i+1}'] = df[i+1] - df[i]

# Select features for anomaly detection
feature_cols = ['contract_length', 'monthly_usage_gb', 'avg_monthly_charges', 'customer_support_calls'] + [f'usage_change_{i}_{i+1}' for i in range(months - 1)]

X = df[feature_cols]

# Data scaling
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Anomaly detection using Isolation Forest
model = IsolationForest(n_estimators=100, contamination=0.05, random_state=42) # Adjust contamination
model.fit(X_scaled)
df['anomaly'] = model.predict(X_scaled)

# Evaluate anomaly detection performance (using churn as ground truth)
df['is_anomaly'] = df['anomaly'].apply(lambda x: 1 if x == -1 else 0)

# Calculate confusion matrix and classification report
conf_matrix = confusion_matrix(df['churned'], df['is_anomaly'])
class_report = classification_report(df['churned'], df['is_anomaly'])

print("Confusion Matrix:\n", conf_matrix)
print("\nClassification Report:\n", class_report)

# Visualize anomalies
plt.figure(figsize=(10, 6))
sns.scatterplot(x='monthly_usage_gb', y='avg_monthly_charges', hue='anomaly', data=df)
plt.title('Anomaly Detection Results')
plt.show()

# Identify and print potential churn candidates based on anomalies
potential_churn = df[df['anomaly'] == -1]
print("\nPotential Churn Candidates (Anomalies):\n", potential_churn[['customer_id', 'churned']])