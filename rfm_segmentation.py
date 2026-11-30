"""
Ecommerce Customer Analytics - RFM Segmentation
Dataset : Online Retail II (UK online retail, 2009-2011)
Author  : Suranjan Gaur

Steps:
1. Load the cleaned data (exported from SQL Server)
2. Calculate Recency, Frequency, Monetary (RFM)
3. Score customers and assign business segments
4. Merge RFM results back to transactions and export for Power BI
"""

import pandas as pd


# ------------------------------------------------------------------
# 1. LOAD DATA
# ------------------------------------------------------------------
COLUMNS = [
    'Invoice', 'StockCode', 'Description', 'Quantity',
    'InvoiceDate', 'Price', 'Customer_ID', 'Country', 'SourceSheet'
]

df = pd.read_csv('resultcleaned.csv', header=None, low_memory=False)
df.columns = COLUMNS
df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])

print(df.shape)
df.info()


# ------------------------------------------------------------------
# 2. FILTER DATA AND CALCULATE RFM
# ------------------------------------------------------------------
# Keep only rows with a known customer and positive quantity
rfm_data = df[(df['Customer_ID'].notna()) & (df['Quantity'] > 0)].copy()

# Reference date for calculating recency
snapshot_date = pd.to_datetime('2011-12-10')

rfm = rfm_data.groupby('Customer_ID').agg(
    Recency=('InvoiceDate', lambda x: (snapshot_date - x.max()).days),
    Frequency=('Invoice', 'nunique'),
    Monetary=('Quantity', lambda x: (x * rfm_data.loc[x.index, 'Price']).sum())
).reset_index()


# ------------------------------------------------------------------
# 3. SCORE CUSTOMERS (1-5) AND ASSIGN SEGMENTS
# ------------------------------------------------------------------
rfm['R_Score'] = pd.qcut(rfm['Recency'], 5, labels=[5, 4, 3, 2, 1]).astype(int)
rfm['F_Score'] = pd.qcut(rfm['Frequency'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm['M_Score'] = pd.qcut(rfm['Monetary'], 5, labels=[1, 2, 3, 4, 5]).astype(int)


def segment_customer(row):
    """Assign a business segment based on R, F, M scores."""
    if row['R_Score'] >= 4 and row['F_Score'] >= 4 and row['M_Score'] >= 4:
        return 'Champions'
    elif row['R_Score'] >= 3 and row['F_Score'] >= 3:
        return 'Loyal'
    elif row['R_Score'] >= 2 and row['F_Score'] >= 3:
        return 'At Risk'
    elif row['R_Score'] >= 4 and row['F_Score'] >= 2:
        return 'New'
    elif row['R_Score'] >= 3 and row['F_Score'] >= 2:
        return 'Needs Attention'
    else:
        return 'Lost'


rfm['Segment'] = rfm.apply(segment_customer, axis=1)

# Customers inactive for more than 90 days are marked as churned
rfm['IsChurned'] = rfm['Recency'] > 90


# ------------------------------------------------------------------
# 4. MERGE RFM RESULTS BACK TO TRANSACTIONS AND EXPORT
# ------------------------------------------------------------------
df = df[(df['Customer_ID'].notna()) & (df['Quantity'] > 0)].copy()
df['InvoiceMonth'] = df['InvoiceDate'].dt.to_period('M').dt.to_timestamp()
df['Revenue'] = df['Quantity'] * df['Price']

df_final = df.merge(
    rfm[['Customer_ID', 'Recency', 'Frequency', 'Monetary',
         'R_Score', 'F_Score', 'M_Score', 'Segment', 'IsChurned']],
    on='Customer_ID',
    how='left'
)

# Final dataset used for the Power BI dashboard
df_final.to_excel('EcommerceDashboardData.xlsx', index=False)
print("Export complete:", df_final.shape)