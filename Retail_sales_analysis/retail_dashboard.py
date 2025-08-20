import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import base64
from io import BytesIO

# ===============================
# Load Data
# ===============================
conn = sqlite3.connect("retail_sales.db")
df = pd.read_sql("SELECT * FROM sales", conn)
conn.close()

# ===============================
# Data Aggregations
# ===============================
# 1. Sales by Category
sales_by_category = df.groupby("ProductCategory")["Sales"].sum().reset_index()

# 2. Monthly Sales Trend
monthly_sales = df.groupby("YearMonth")["Sales"].sum().reset_index()

# 3. Sales by Region
sales_by_region = df.groupby("Region")["Sales"].sum().reset_index()

# 4. Top 5 Categories by Sales
top_products = (
    df.groupby("ProductCategory")["Sales"]
    .sum()
    .reset_index()
    .sort_values(by="Sales", ascending=False)
    .head(5)
)

# ===============================
# Helper function to convert plots → base64
# ===============================
def fig_to_base64(fig):
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")

# ===============================
# Create Visuals
# ===============================

# 1. Sales by Category (Bar Chart)
fig1, ax1 = plt.subplots(figsize=(6,4))
sns.barplot(data=sales_by_category, x="ProductCategory", y="Sales", ax=ax1, palette="Blues_d")
ax1.set_title("Total Sales by Category")
ax1.set_xticklabels(ax1.get_xticklabels(), rotation=45, ha="right")
img1 = fig_to_base64(fig1)

# 2. Monthly Sales Trend (Line Chart)
fig2, ax2 = plt.subplots(figsize=(6,4))
sns.lineplot(data=monthly_sales, x="YearMonth", y="Sales", marker="o", ax=ax2)
ax2.set_title("Monthly Sales Trend")
ax2.set_xticklabels(ax2.get_xticklabels(), rotation=45, ha="right")
img2 = fig_to_base64(fig2)

# 3. Sales by Region (Pie Chart)
fig3, ax3 = plt.subplots(figsize=(6,4))
ax3.pie(sales_by_region["Sales"], labels=sales_by_region["Region"], autopct="%1.1f%%", startangle=140)
ax3.set_title("Sales Distribution by Region")
img3 = fig_to_base64(fig3)

# 4. Top 5 Product Categories (Bar Chart)
fig4, ax4 = plt.subplots(figsize=(6,4))
sns.barplot(data=top_products, x="ProductCategory", y="Sales", ax=ax4, palette="Greens_d")
ax4.set_title("Top 5 Product Categories")
ax4.set_xticklabels(ax4.get_xticklabels(), rotation=45, ha="right")
img4 = fig_to_base64(fig4)

plt.close("all")  # Close all plots

# ===============================
# Build HTML Dashboard
# ===============================
html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Retail Sales Dashboard</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            background-color: #f4f6f9;
            margin: 0;
            padding: 20px;
        }}
        h1 {{
            text-align: center;
            color: #333;
        }}
        .dashboard {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-top: 30px;
        }}
        .card {{
            background: white;
            border-radius: 12px;
            padding: 15px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            text-align: center;
        }}
        .card h2 {{
            font-size: 18px;
            margin-bottom: 10px;
            color: #444;
        }}
        img {{
            max-width: 100%;
            border-radius: 8px;
        }}
    </style>
</head>
<body>
    <h1>📊 Retail Sales Dashboard</h1>
    <div class="dashboard">
        <div class="card">
            <h2>Total Sales by Category</h2>
            <img src="data:image/png;base64,{img1}" alt="Sales by Category">
        </div>
        <div class="card">
            <h2>Monthly Sales Trend</h2>
            <img src="data:image/png;base64,{img2}" alt="Monthly Sales">
        </div>
        <div class="card">
            <h2>Sales Distribution by Region</h2>
            <img src="data:image/png;base64,{img3}" alt="Sales by Region">
        </div>
        <div class="card">
            <h2>Top 5 Product Categories</h2>
            <img src="data:image/png;base64,{img4}" alt="Top Products">
        </div>
    </div>
</body>
</html>
"""

# ===============================
# Save HTML File
# ===============================
with open("retail_dashboard.html", "w", encoding="utf-8") as f:
    f.write(html_content)

print("✅ Dashboard generated: retail_dashboard.html")
