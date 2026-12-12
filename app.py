
import os
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Ecommerce Sales Dashboard",
    page_icon="📊",
    layout="wide"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

RAW_FILE = os.path.join(
    BASE_DIR,
    "Ecommerce Sales Analysis.csv"
)

CLEAN_FILE = os.path.join(
    BASE_DIR,
    "cleaned_ecommerce_sales.csv"
)

# =====================================================
# 2. LOAD AND CLEAN DATA
# =====================================================

@st.cache_data
def load_data():

    if os.path.exists(CLEAN_FILE):
        df = pd.read_csv(CLEAN_FILE)

    elif os.path.exists(RAW_FILE):
        df = pd.read_csv(RAW_FILE)

    else:
        st.error(
            "Dataset not found. "
            "Place Ecommerce Sales Analysis.csv "
            "in the same folder as this Python file."
        )
        st.stop()

    # Clean column names
    df.columns = df.columns.str.strip()

    # Required columns
    required_columns = [
        "Order ID",
        "Order Date",
        "Ship Date",
        "Ship Mode",
        "Region",
        "Category",
        "Sub-Category",
        "Segment",
        "Sales",
        "Profit",
        "Quantity",
        "Discount",
        "Product Name"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        st.error(
            f"Missing columns in dataset: {missing_columns}"
        )
        st.stop()

    # Clean text columns
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype("string").str.strip()

    # Convert dates
    df["Order Date"] = pd.to_datetime(
        df["Order Date"],
        errors="coerce",
        dayfirst=True
    )

    df["Ship Date"] = pd.to_datetime(
        df["Ship Date"],
        errors="coerce",
        dayfirst=True
    )

    # Convert numerical columns
    numeric_columns = [
        "Sales",
        "Profit",
        "Quantity",
        "Discount"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        ).fillna(0)

    # Remove records with invalid order dates
    df = df.dropna(
        subset=["Order Date"]
    )

    # Remove duplicates
    subset_columns = [
        col for col in df.columns
        if col != "Row ID"
    ]

    df = df.drop_duplicates(
        subset=subset_columns
    ).reset_index(drop=True)

    # Create additional columns
    df["Year"] = df["Order Date"].dt.year

    df["Order Month"] = (
        df["Order Date"].dt.to_period("M").astype(str)
    )

    df["Shipping Days"] = (
        df["Ship Date"] - df["Order Date"]
    ).dt.days

    df["Profit Margin (%)"] = np.where(
        df["Sales"] > 0,
        (df["Profit"] / df["Sales"]) * 100,
        0
    )

    return df


df = load_data()

# =====================================================
# 3. SIDEBAR FILTERS
# =====================================================

st.sidebar.title("Dashboard Filters")

years = sorted(
    df["Year"].dropna().unique().tolist()
)

regions = sorted(
    df["Region"].dropna().dropna().unique().tolist()
)

categories = sorted(
    df["Category"].dropna().unique().tolist()
)

segments = sorted(
    df["Segment"].dropna().unique().tolist()
)

selected_years = st.sidebar.multiselect(
    "Select Year",
    years,
    default=years
)

selected_regions = st.sidebar.multiselect(
    "Select Region",
    regions,
    default=regions
)

selected_categories = st.sidebar.multiselect(
    "Select Category",
    categories,
    default=categories
)

selected_segments = st.sidebar.multiselect(
    "Customer Segment",
    segments,
    default=segments
)

# =====================================================
# 4. FILTER DATA
# =====================================================

filtered_df = df[
    df["Year"].isin(selected_years)
    & df["Region"].isin(selected_regions)
    & df["Category"].isin(selected_categories)
    & df["Segment"].isin(selected_segments)
]

if filtered_df.empty:
    st.warning(
        "No data available for selected filters."
    )
    st.stop()

# =====================================================
# 5. DASHBOARD HEADER
# =====================================================

st.title("📊 Ecommerce Sales Analytics Dashboard")

st.caption(
    "Interactive analysis of sales, profit, "
    "categories, regions and shipping performance."
)

# =====================================================
# 6. KEY PERFORMANCE INDICATORS
# =====================================================

total_sales = filtered_df["Sales"].sum()

total_profit = filtered_df["Profit"].sum()

total_quantity = filtered_df["Quantity"].sum()

total_orders = filtered_df["Order ID"].nunique()

profit_margin = (
    total_profit / total_sales * 100
    if total_sales > 0 else 0
)

k1, k2, k3, k4, k5 = st.columns(5)

k1.metric(
    "Total Sales",
    f"${total_sales:,.2f}"
)

k2.metric(
    "Total Profit",
    f"${total_profit:,.2f}"
)

k3.metric(
    "Profit Margin",
    f"{profit_margin:.2f}%"
)

k4.metric(
    "Units Sold",
    f"{total_quantity:,.0f}"
)

k5.metric(
    "Unique Orders",
    f"{total_orders:,}"
)

st.divider()

# =====================================================
# 7. MONTHLY SALES AND PROFIT TREND
# =====================================================

col1, col2 = st.columns((1.4, 1))

with col1:

    st.subheader("Monthly Sales & Profit Trend")

    monthly_df = (
        filtered_df.set_index("Order Date")
        .resample("MS")[["Sales", "Profit"]]
        .sum()
        .reset_index()
    )

    fig = px.line(
        monthly_df,
        x="Order Date",
        y=["Sales", "Profit"],
        markers=True,
        labels={
            "value": "Amount ($)",
            "variable": "Metric",
            "Order Date": "Month"
        }
    )

    fig.update_layout(height=380)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# 8. CATEGORY PERFORMANCE
# =====================================================

with col2:

    st.subheader("Sales vs Profit by Category")

    category_df = (
        filtered_df.groupby(
            "Category",
            as_index=False
        )[["Sales", "Profit"]]
        .sum()
        .sort_values(
            "Sales",
            ascending=False
        )
    )

    fig = px.bar(
        category_df,
        x="Category",
        y=["Sales", "Profit"],
        barmode="group",
        labels={
            "value": "Amount ($)",
            "variable": "Metric"
        }
    )

    fig.update_layout(height=380)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# 9. TOP SUB-CATEGORIES
# =====================================================

col3, col4 = st.columns((1.2, 1))

with col3:

    st.subheader("Top 10 Sub-Categories by Sales")

    subcategory_df = (
        filtered_df.groupby(
            "Sub-Category",
            as_index=False
        )[["Sales", "Profit"]]
        .sum()
        .nlargest(10, "Sales")
        .sort_values("Sales")
    )

    fig = px.bar(
        subcategory_df,
        x="Sales",
        y="Sub-Category",
        orientation="h",
        color="Profit",
        color_continuous_scale="RdYlGn",
        labels={
            "Sales": "Total Sales ($)",
            "Profit": "Total Profit ($)"
        }
    )

    fig.update_layout(height=400)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# 10. REGIONAL SALES DISTRIBUTION
# =====================================================

with col4:

    st.subheader("Sales Share by Region")

    region_df = (
        filtered_df.groupby(
            "Region",
            as_index=False
        )["Sales"]
        .sum()
    )

    fig = px.pie(
        region_df,
        names="Region",
        values="Sales",
        hole=0.45
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    fig.update_layout(height=400)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# 11. DISCOUNT IMPACT ON PROFIT
# =====================================================

col5, col6 = st.columns((1.2, 1))

with col5:

    st.subheader("Discount Impact on Profit")

    fig = px.scatter(
        filtered_df,
        x="Discount",
        y="Profit",
        color="Category",
        opacity=0.6,
        hover_data=[
            "Product Name",
            "Sales",
            "Quantity"
        ],
        labels={
            "Discount": "Discount Rate",
            "Profit": "Profit ($)"
        }
    )

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="red"
    )

    fig.update_layout(height=380)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# 12. SHIPPING MODE ANALYSIS
# =====================================================

with col6:

    st.subheader("Orders by Shipping Mode")

    shipping_df = (
        filtered_df.groupby("Ship Mode")
        .agg(
            Orders=("Order ID", "nunique"),
            Avg_Shipping_Days=("Shipping Days", "mean")
        )
        .reset_index()
        .sort_values(
            "Orders",
            ascending=False
        )
    )

    fig = px.bar(
        shipping_df,
        x="Ship Mode",
        y="Orders",
        color="Ship Mode",
        text="Orders",
        hover_data=["Avg_Shipping_Days"]
    )

    fig.update_traces(
        textposition="outside"
    )

    fig.update_layout(
        height=380,
        showlegend=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# 13. DATASET PREVIEW
# =====================================================

st.divider()

st.subheader("Filtered Dataset Preview")

st.write(
    f"Total filtered records: {len(filtered_df):,}"
)

st.dataframe(
    filtered_df.head(100),
    use_container_width=True
)

# =====================================================
# 14. DOWNLOAD FILTERED DATA
# =====================================================

csv_data = filtered_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="⬇️ Download Filtered Dataset as CSV",
    data=csv_data,
    file_name="filtered_ecommerce_sales.csv",
    mime="text/csv"
)

st.success(
    "Ecommerce Dashboard Loaded Successfully!"
)
