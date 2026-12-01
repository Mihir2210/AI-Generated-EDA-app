DATA_PATH = "Churn (5).csv"

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Load dataset
df = pd.read_csv(DATA_PATH)

# KPI 1: Total Customers
total_customers = df["customerID"].count()
print(f"Total Customers: {total_customers}")

# KPI 2: Average Tenure (Months)
avg_tenure = df["tenure"].mean()
print(f"Average Tenure (Months): {avg_tenure:.2f}")

# KPI 3: Average Monthly Charges
avg_monthly = df["MonthlyCharges"].mean()
print(f"Average Monthly Charges: ${avg_monthly:.2f}")

# KPI 4: Churn Categories
churn_categories = df["Churn"].nunique()
print(f"Churn Categories: {churn_categories}")

# KPI 5: Senior Citizen Proportion
senior_prop = df["SeniorCitizen"].mean()
print(f"Senior Citizen Proportion: {senior_prop:.2%}")

# KPI 6: Unique Payment Methods
unique_payments = df["PaymentMethod"].nunique()
print(f"Unique Payment Methods: {unique_payments}")

# Chart 1: Churn Distribution (pie)
plt.figure(figsize=(6, 6))
df["Churn"].value_counts().plot.pie(autopct="%1.1f%%", title="Churn Distribution")
plt.ylabel("")
plt.savefig("churn_distribution.png")
plt.show()

# Chart 2: Churn by Contract Type (bar)
plt.figure(figsize=(8, 5))
sns.countplot(data=df, x="Contract", hue="Churn")
plt.title("Churn by Contract Type")
plt.xlabel("Contract")
plt.ylabel("Count")
plt.savefig("churn_by_contract.png")
plt.show()

# Chart 3: Churn by Internet Service (bar)
plt.figure(figsize=(8, 5))
sns.countplot(data=df, x="InternetService", hue="Churn")
plt.title("Churn by Internet Service")
plt.xlabel("Internet Service")
plt.ylabel("Count")
plt.savefig("churn_by_internet.png")
plt.show()

# Chart 4: Monthly Charges Distribution by Churn (box)
plt.figure(figsize=(8, 5))
sns.boxplot(data=df, x="Churn", y="MonthlyCharges")
plt.title("Monthly Charges Distribution by Churn")
plt.xlabel("Churn")
plt.ylabel("Monthly Charges")
plt.savefig("monthly_charges_by_churn.png")
plt.show()

# Chart 5: Tenure vs Monthly Charges by Churn (scatter)
plt.figure(figsize=(8, 5))
sns.scatterplot(data=df, x="tenure", y="MonthlyCharges", hue="Churn")
plt.title("Tenure vs Monthly Charges by Churn")
plt.xlabel("Tenure")
plt.ylabel("Monthly Charges")
plt.savefig("tenure_vs_charges.png")
plt.show()

# Chart 6: Churn by Payment Method (bar)
plt.figure(figsize=(10, 5))
sns.countplot(data=df, x="PaymentMethod", hue="Churn")
plt.title("Churn by Payment Method")
plt.xlabel("Payment Method")
plt.ylabel("Count")
plt.xticks(rotation=45)
plt.savefig("churn_by_payment.png")
plt.show()