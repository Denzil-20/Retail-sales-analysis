# Retail Sales & Customer Insights Dashboard (End-to-End)
# Run: python retail_sales_analysis.py

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.express as px
from sqlalchemy import create_engine
from pathlib import Path

DATA_PATH = Path("retail_sales.csv")
DB_PATH = Path("retail_sales.db")

def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["OrderDate"])
    # Basic sanity checks
    expected_cols = {"OrderID","OrderDate","CustomerID","ProductCategory","Region","Sales","Quantity","Profit","Discount"}
    missing = expected_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in CSV: {missing}")
    return df

def clean_and_feature_engineer(df: pd.DataFrame) -> pd.DataFrame:
    # Drop duplicates, handle nulls
    df = df.drop_duplicates().dropna(subset=["OrderID","OrderDate","CustomerID","ProductCategory","Region","Sales","Quantity","Profit"])
    # Ensure dtypes
    df["Sales"] = pd.to_numeric(df["Sales"], errors="coerce")
    df["Profit"] = pd.to_numeric(df["Profit"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce").astype(int)
    df = df.dropna(subset=["Sales","Profit","Quantity"])

    # Feature: YearMonth
    df["YearMonth"] = df["OrderDate"].dt.to_period("M").dt.to_timestamp()
    # Feature: ProfitMargin
    df["ProfitMargin"] = np.where(df["Sales"] > 0, df["Profit"] / df["Sales"], np.nan)
    return df

def write_to_sqlite(df: pd.DataFrame, db_path: Path):
    engine = create_engine(f"sqlite:///{db_path}")
    df.to_sql("sales", con=engine, if_exists="replace", index=False)
    # Example query
    q = "SELECT Region, ROUND(SUM(Sales),2) as TotalSales FROM sales GROUP BY Region ORDER BY TotalSales DESC"
    regional_sales = pd.read_sql(q, con=engine)
    return regional_sales

def eda_static_charts(df: pd.DataFrame):
    # Category Sales
    cat_sales = df.groupby("ProductCategory")["Sales"].sum().sort_values(ascending=False)

    plt.figure(figsize=(9,5))
    plt.bar(cat_sales.index, cat_sales.values)
    plt.title("Total Sales by Product Category")
    plt.ylabel("Sales")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig("category_sales.png")
    plt.close()

    # Monthly Sales Trend
    monthly = df.groupby("YearMonth")["Sales"].sum()
    plt.figure(figsize=(10,5))
    plt.plot(monthly.index, monthly.values, marker="o")
    plt.title("Monthly Sales Trend")
    plt.ylabel("Sales")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig("monthly_sales.png")
    plt.close()

def interactive_chart(regional_sales: pd.DataFrame):
    fig = px.bar(regional_sales, x="Region", y="TotalSales", title="Regional Sales (Interactive)")
    fig.write_html("regional_sales.html", include_plotlyjs="cdn")

def rfm_analysis(df: pd.DataFrame) -> pd.DataFrame:
    today = df["OrderDate"].max() + pd.Timedelta(days=1)
    rfm = df.groupby("CustomerID").agg(
        Recency=("OrderDate", lambda x: (today - x.max()).days),
        Frequency=("OrderID", "count"),
        Monetary=("Sales", "sum")
    )
    # Simple scoring (1-5) based on quantiles
    rfm["R_Score"] = pd.qcut(rfm["Recency"], 5, labels=[5,4,3,2,1]).astype(int)
    rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1,2,3,4,5]).astype(int)
    rfm["M_Score"] = pd.qcut(rfm["Monetary"], 5, labels=[1,2,3,4,5]).astype(int)
    rfm["RFM_Segment"] = rfm["R_Score"].astype(str) + rfm["F_Score"].astype(str) + rfm["M_Score"].astype(str)
    rfm["RFM_Score"] = rfm[["R_Score","F_Score","M_Score"]].sum(axis=1)
    return rfm.sort_values("RFM_Score", ascending=False)

def export_excel(df: pd.DataFrame, rfm: pd.DataFrame, regional_sales: pd.DataFrame):
    with pd.ExcelWriter("sales_report.xlsx", engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Raw Data", index=False)
        (df.groupby("ProductCategory")["Sales"].sum().sort_values(ascending=False)
          .to_frame("Sales")).to_excel(writer, sheet_name="Category Sales")
        (df.groupby("YearMonth")["Sales"].sum()
          .to_frame("Sales")).to_excel(writer, sheet_name="Monthly Sales")
        regional_sales.to_excel(writer, sheet_name="Regional Sales", index=False)
        rfm.to_excel(writer, sheet_name="Customer RFM")

def main():
    print("Loading data...")
    df = load_data(DATA_PATH)
    print("Cleaning & feature engineering...")
    df = clean_and_feature_engineer(df)
    print("Writing to SQLite & running sample query...")
    regional_sales = write_to_sqlite(df, DB_PATH)
    print(regional_sales)

    print("Creating static charts...")
    eda_static_charts(df)

    print("Creating interactive chart...")
    interactive_chart(regional_sales)

    print("Running RFM analysis...")
    rfm = rfm_analysis(df)
    print(rfm.head())

    print("Exporting Excel report...")
    export_excel(df, rfm, regional_sales)
    print("Done! Outputs: category_sales.png, monthly_sales.png, regional_sales.html, sales_report.xlsx, retail_sales.db")

if __name__ == "__main__":
    main()
