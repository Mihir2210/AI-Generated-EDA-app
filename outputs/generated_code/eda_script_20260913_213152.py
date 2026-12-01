DATA_PATH = "Churn (5).csv"

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Read dataset
df = pd.read_csv(DATA_PATH)

# KPI 1: Total Customers
total_customers = df["customerID"].count()
print(f"Total Customers: {total_customers}")

# KPI 2: Unique Churn Labels
unique_churn = df["Churn"].nunique()
print(f"Unique Churn Labels: {unique_churn}")

# KPI 3: Average Tenure (Months)
avg_tenure = df["tenure"].mean()
print(f"Average Tenure (Months): {avg_tenure:.2f}")

# KPI 4: Average Monthly Charges
avg_monthly = df["MonthlyCharges"].mean()
print(f"Average Monthly Charges: ${avg_monthly:.2f}")

# KPI 5: Senior Citizen Percentage
senior_pct = df["SeniorCitizen"].mean()
print(f"Senior Citizen Percentage: {senior_pct:.2%}")

# KPI 6: Max Tenure Observed
max_tenure = df["tenure"].max()
print(f"Max Tenure Observed: {max_tenure}")

# KPI 7: Payment Methods Count
payment_methods = df["PaymentMethod"].nunique()
print(f"Payment Methods Count: {payment_methods}")

# Chart 1: Churn Distribution (pie)
fig, ax = plt.subplots()
df["Churn"].value_counts().plot.pie(autopct="%1.1f%%", ax=ax)
plt.title("Churn Distribution")
plt.savefig("churn_distribution.png")
plt.show()

# Chart 2: Churn by Contract Type (bar)
plt.figure()
sns.countplot(x="Contract", hue="Churn", data=df)
plt.title("Churn by Contract Type")
plt.xlabel("Contract")
plt.ylabel("Count")
plt.savefig("churn_by_contract.png")
plt.show()

# Chart 3: Churn by Internet Service (bar)
plt.figure()
sns.countplot(x="InternetService", hue="Churn", data=df)
plt.title("Churn by Internet Service")
plt.xlabel("Internet Service")
plt.ylabel("Count")
plt.savefig("churn_by_internet.png")
plt.show()

# Chart 4: Churn by Payment Method (bar)
plt.figure()
sns.countplot(x="PaymentMethod", hue="Churn", data=df)
plt.title("Churn by Payment Method")
plt.xlabel("Payment Method")
plt.xticks(rotation=45)
plt.ylabel("Count")
plt.savefig("churn_by_payment.png")
plt.show()

# Chart 5: Tenure Distribution by Churn Status (histogram)
plt.figure()
sns.histplot(x="tenure", hue="Churn", data=df, bins=30, kde=True)
plt.title("Tenure Distribution by Churn Status")
plt.xlabel("Tenure (Months)")
plt.ylabel("Count")
plt.savefig("tenure_by_churn.png")
plt.show()

# Chart 6: Monthly Charges by Churn Status (box)
plt.figure()
sns.boxplot(x="Churn", y="MonthlyCharges", data=df)
plt.title("Monthly Charges by Churn Status")
plt.xlabel("Churn")
plt.ylabel("Monthly Charges")
plt.savefig("monthly_charges_by_churn.png")
plt.show()

# Chart 7: Contract and Internet Service Heatmap
churn_map = df["Churn"].map({"Yes": 1, "No": 0})
pivot = pd.crosstab(df["Contract"], df["InternetService"], values=churn_map, aggfunc="mean")
plt.figure()
sns.heatmap(pivot, annot=True, fmt=".2f", cmap="YlOrRd")
plt.title("Contract and Internet Service Heatmap")
plt.xlabel("Internet Service")
plt.ylabel("Contract")
plt.savefig("contract_internet_heatmap.png")
plt.show()