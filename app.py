import streamlit as st
import pandas as pd

st.set_page_config(page_title="PC Sales Dashboard", layout="wide")

@st.cache_data
def load_data():
    df = pd.read_csv(
        "pc_data.csv",
        parse_dates=["Purchase Date", "Ship Date"],
        na_values=["N/A"],
        keep_default_na=True,
    )
    df["Storage Capacity"] = df["Storage Capacity"].astype(str)
    df["RAM"] = df["RAM"].astype(str)
    return df


def build_dimensions(df):
    dim_shop = (
        df[
            [
                "Continent",
                "Country or State",
                "Province or City",
                "Shop Name",
                "Shop Age",
            ]
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    dim_shop.insert(0, "ShopID", range(1, len(dim_shop) + 1))

    dim_product = (
        df[
            [
                "PC Make",
                "PC Model",
                "Storage Type",
                "Storage Capacity",
                "RAM",
                "PC Market Price",
            ]
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    dim_product.insert(0, "ProductID", range(1, len(dim_product) + 1))

    dim_customer = (
        df[
            [
                "Customer Name",
                "Customer Surname",
                "Customer Contact Number",
                "Customer Email Address",
                "Channel",
                "Priority",
            ]
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    dim_customer.insert(0, "CustomerID", range(1, len(dim_customer) + 1))

    dim_sales = (
        df[
            [
                "Sales Person Name",
                "Sales Person Department",
                "Payment Method",
            ]
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    dim_sales.insert(0, "SalesPersonID", range(1, len(dim_sales) + 1))

    dim_date = (
        df[["Purchase Date", "Ship Date"]].drop_duplicates().reset_index(drop=True)
    )
    dim_date.insert(0, "DateID", range(1, len(dim_date) + 1))

    return dim_shop, dim_product, dim_customer, dim_sales, dim_date


def build_fact_table(df, dim_shop, dim_product, dim_customer, dim_sales, dim_date):
    fact = df.merge(
        dim_shop,
        on=["Continent", "Country or State", "Province or City", "Shop Name", "Shop Age"],
        how="left",
    ).merge(
        dim_product,
        on=["PC Make", "PC Model", "Storage Type", "Storage Capacity", "RAM", "PC Market Price"],
        how="left",
    ).merge(
        dim_customer,
        on=[
            "Customer Name",
            "Customer Surname",
            "Customer Contact Number",
            "Customer Email Address",
            "Channel",
            "Priority",
        ],
        how="left",
    ).merge(
        dim_sales,
        on=["Sales Person Name", "Sales Person Department", "Payment Method"],
        how="left",
    ).merge(
        dim_date,
        on=["Purchase Date", "Ship Date"],
        how="left",
    )

    fact = fact[
        [
            "ShopID",
            "ProductID",
            "CustomerID",
            "SalesPersonID",
            "DateID",
            "Purchase Date",
            "Ship Date",
            "Cost Price",
            "Sale Price",
            "Discount Amount",
            "Finance Amount",
            "Cost of Repairs",
            "Total Sales per Employee",
            "Credit Score",
            "PC Market Price",
            "Payment Method",
            "Channel",
            "Priority",
        ]
    ].copy()
    fact.insert(0, "SaleID", range(1, len(fact) + 1))
    return fact


def filter_data(df):
    st.sidebar.header("Filters")
    continents = st.sidebar.multiselect(
        "Continent",
        options=sorted(df["Continent"].dropna().unique()),
        default=sorted(df["Continent"].dropna().unique()),
    )
    payment_methods = st.sidebar.multiselect(
        "Payment Method",
        options=sorted(df["Payment Method"].dropna().unique()),
        default=sorted(df["Payment Method"].dropna().unique()),
    )
    departments = st.sidebar.multiselect(
        "Sales Person Department",
        options=sorted(df["Sales Person Department"].dropna().unique()),
        default=sorted(df["Sales Person Department"].dropna().unique()),
    )
    years = st.sidebar.multiselect(
        "Purchase Year",
        options=sorted(df["Purchase Date"].dt.year.dropna().unique()),
        default=sorted(df["Purchase Date"].dt.year.dropna().unique()),
    )

    filtered = df[
        df["Continent"].isin(continents)
        & df["Payment Method"].isin(payment_methods)
        & df["Sales Person Department"].isin(departments)
        & df["Purchase Date"].dt.year.isin(years)
    ]
    return filtered


def render_dashboard(df, dim_shop, dim_product, dim_customer, dim_sales, dim_date, fact):
    st.title("PC Sales Dashboard")
    st.markdown(
        "This Streamlit dashboard loads `pc_data.csv` and builds dimension tables plus a sales fact table for reporting."
    )

    st.markdown("---")
    st.header("Data Model Summary")
    st.markdown(
        "The dashboard defines a star schema: dimension tables store descriptive attributes, and the fact table stores sales measures."
    )

    st.subheader("Dimension Tables")
    st.write(
        "Shop, Product, Customer, Sales Person, and Date dimensions are derived from the dataset."
    )
    st.write(
        {
            "Shop Dimension": dim_shop.shape,
            "Product Dimension": dim_product.shape,
            "Customer Dimension": dim_customer.shape,
            "Sales Person Dimension": dim_sales.shape,
            "Date Dimension": dim_date.shape,
        }
    )

    st.subheader("Fact Table")
    st.write(f"Fact table rows: {len(fact)} columns: {fact.shape[1]}")

    st.markdown("---")
    st.header("Interactive Sales Overview")

    filtered_df = filter_data(df)
    st.write(f"Filtered transactions: {len(filtered_df)}")

    metrics_col1, metrics_col2, metrics_col3, metrics_col4 = st.columns(4)
    metrics_col1.metric("Revenue", f"${filtered_df['Sale Price'].sum():,.0f}")
    metrics_col2.metric("Avg Sale Price", f"${filtered_df['Sale Price'].mean():,.2f}")
    metrics_col3.metric("Total Discount", f"${filtered_df['Discount Amount'].sum():,.0f}")
    metrics_col4.metric("Avg Credit Score", f"{filtered_df['Credit Score'].mean():.1f}")

    st.subheader("Sales by Continent")
    continent_sales = (
        filtered_df.groupby("Continent")["Sale Price"].sum().reset_index().sort_values("Sale Price", ascending=False)
    )
    st.bar_chart(continent_sales.rename(columns={"Sale Price": "Total Sale Price"}).set_index("Continent"))

    st.subheader("Sales by Payment Method")
    payment_sales = (
        filtered_df.groupby("Payment Method")["Sale Price"].sum().reset_index().sort_values("Sale Price", ascending=False)
    )
    st.bar_chart(payment_sales.rename(columns={"Sale Price": "Total Sale Price"}).set_index("Payment Method"))

    st.subheader("Top 10 PC Models")
    product_counts = filtered_df["PC Model"].value_counts().head(10).rename_axis("PC Model").reset_index(name="Count")
    st.bar_chart(product_counts.set_index("PC Model"))

    st.markdown("---")
    st.header("Data Tables")

    with st.expander("Show Shop Dimension"):
        st.dataframe(dim_shop)

    with st.expander("Show Product Dimension"):
        st.dataframe(dim_product)

    with st.expander("Show Customer Dimension"):
        st.dataframe(dim_customer)

    with st.expander("Show Sales Person Dimension"):
        st.dataframe(dim_sales)

    with st.expander("Show Date Dimension"):
        st.dataframe(dim_date)

    with st.expander("Show Fact Table"):
        st.dataframe(fact)


if __name__ == "__main__":
    raw_data = load_data()
    dim_shop, dim_product, dim_customer, dim_sales, dim_date = build_dimensions(raw_data)
    fact_table = build_fact_table(raw_data, dim_shop, dim_product, dim_customer, dim_sales, dim_date)
    render_dashboard(raw_data, dim_shop, dim_product, dim_customer, dim_sales, dim_date, fact_table)
