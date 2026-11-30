"""
Data Analysis Module
Provides functions for analyzing uploaded data: summary stats, data quality reports, and visualizations.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st


def get_data_overview(df: pd.DataFrame) -> dict:
    """Return a high-level overview of the DataFrame."""
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "total_cells": df.size,
        "missing_cells": int(df.isnull().sum().sum()),
        "missing_pct": round(df.isnull().sum().sum() / df.size * 100, 2) if df.size > 0 else 0,
        "duplicate_rows": int(df.duplicated().sum()),
        "numeric_cols": len(df.select_dtypes(include=[np.number]).columns),
        "text_cols": len(df.select_dtypes(include=["object", "string"]).columns),
        "datetime_cols": len(df.select_dtypes(include=["datetime64"]).columns),
        "memory_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
    }


def get_column_details(df: pd.DataFrame) -> pd.DataFrame:
    """Return per-column details as a DataFrame."""
    details = []
    for col in df.columns:
        series = df[col]
        detail = {
            "Column": col,
            "Type": str(series.dtype),
            "Non-Null": int(series.notna().sum()),
            "Missing": int(series.isnull().sum()),
            "Missing %": round(series.isnull().sum() / len(df) * 100, 1) if len(df) > 0 else 0,
            "Unique": int(series.nunique()),
            "Sample Value": str(series.dropna().iloc[0]) if series.notna().any() else "N/A",
        }
        details.append(detail)
    return pd.DataFrame(details)


def detect_issues(df: pd.DataFrame) -> dict:
    """Detect data quality issues and return a structured report."""
    issues = {}

    # 1. Missing values
    missing = df.isnull().sum()
    missing = missing[missing > 0]
    if not missing.empty:
        issues["missing_values"] = {
            "count": int(missing.sum()),
            "columns": missing.to_dict(),
            "rows_affected": int(df[df.isnull().any(axis=1)].shape[0]),
        }

    # 2. Duplicate rows
    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        issues["duplicate_rows"] = {
            "count": dup_count,
            "indices": df[df.duplicated(keep="first")].index.tolist()[:50],  # first 50
        }

    # 3. Whitespace issues in text columns
    text_cols = df.select_dtypes(include=["object", "string"]).columns
    ws_cols = {}
    for col in text_cols:
        stripped = df[col].dropna().astype(str).str.strip()
        original = df[col].dropna().astype(str)
        diff = (stripped != original).sum()
        if diff > 0:
            ws_cols[col] = int(diff)
    if ws_cols:
        issues["whitespace"] = ws_cols

    # 4. Potential numeric columns stored as text
    numeric_text_cols = []
    for col in text_cols:
        non_null = df[col].dropna()
        if len(non_null) == 0:
            continue
        try:
            converted = pd.to_numeric(non_null, errors="coerce")
            success_rate = converted.notna().sum() / len(non_null)
            if success_rate > 0.8:
                numeric_text_cols.append(col)
        except Exception:
            pass
    if numeric_text_cols:
        issues["numeric_as_text"] = numeric_text_cols

    # 5. Inconsistent casing
    case_issues = {}
    for col in text_cols:
        vals = df[col].dropna().astype(str)
        lower_unique = vals.str.lower().nunique()
        actual_unique = vals.nunique()
        if lower_unique < actual_unique and actual_unique <= 50:
            # find groups
            groups = vals.str.lower().value_counts()
            inconsistent = []
            for val in groups.index:
                variants = vals[vals.str.lower() == val].unique().tolist()
                if len(variants) > 1:
                    inconsistent.append(variants)
            if inconsistent:
                case_issues[col] = inconsistent[:10]  # first 10 groups
    if case_issues:
        issues["inconsistent_casing"] = case_issues

    # 6. Outliers (numeric columns, IQR method)
    num_cols = df.select_dtypes(include=[np.number]).columns
    outlier_info = {}
    for col in num_cols:
        series = df[col].dropna()
        if len(series) < 10:
            continue
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = series[(series < lower) | (series > upper)]
        if len(outliers) > 0:
            outlier_info[col] = {
                "count": len(outliers),
                "lower_bound": round(float(lower), 2),
                "upper_bound": round(float(upper), 2),
                "indices": outliers.index.tolist()[:50],
            }
    if outlier_info:
        issues["outliers"] = outlier_info

    # 7. Column name issues
    col_name_issues = []
    for col in df.columns:
        problems = []
        if col != col.strip():
            problems.append("leading/trailing whitespace")
        if " " in col.strip():
            problems.append("contains spaces")
        if col != col.lower():
            problems.append("mixed case")
        if problems:
            col_name_issues.append({"column": col, "issues": problems})
    if col_name_issues:
        issues["column_names"] = col_name_issues

    return issues


def render_overview_metrics(df: pd.DataFrame):
    """Render the data overview as Streamlit metrics."""
    overview = get_data_overview(df)

    cols = st.columns(5)
    cols[0].metric("📊 Rows", f"{overview['rows']:,}")
    cols[1].metric("📋 Columns", overview["columns"])
    cols[2].metric("❌ Missing Cells", f"{overview['missing_cells']:,}", delta=f"{overview['missing_pct']}%", delta_color="inverse")
    cols[3].metric("🔁 Duplicate Rows", f"{overview['duplicate_rows']:,}", delta_color="inverse")
    cols[4].metric("💾 Memory", f"{overview['memory_mb']} MB")


def render_data_quality_chart(df: pd.DataFrame):
    """Render a missing-values heatmap and column type distribution."""
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Missing Values by Column")
        missing = df.isnull().sum().reset_index()
        missing.columns = ["Column", "Missing Count"]
        missing = missing[missing["Missing Count"] > 0].sort_values("Missing Count", ascending=True)

        if missing.empty:
            st.success("✅ No missing values found!")
        else:
            fig = px.bar(
                missing,
                x="Missing Count",
                y="Column",
                orientation="h",
                color="Missing Count",
                color_continuous_scale="Reds",
            )
            fig.update_layout(height=max(300, len(missing) * 30), showlegend=False, margin=dict(l=0, r=0, t=10, b=0))
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("#### Column Type Distribution")
        overview = get_data_overview(df)
        type_data = {
            "Type": ["Numeric", "Text", "DateTime", "Other"],
            "Count": [
                overview["numeric_cols"],
                overview["text_cols"],
                overview["datetime_cols"],
                overview["columns"] - overview["numeric_cols"] - overview["text_cols"] - overview["datetime_cols"],
            ],
        }
        type_df = pd.DataFrame(type_data)
        type_df = type_df[type_df["Count"] > 0]
        fig = px.pie(type_df, values="Count", names="Type", color_discrete_sequence=px.colors.qualitative.Set2)
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, use_container_width=True)


def render_numeric_analysis(df: pd.DataFrame):
    """Show distribution plots for numeric columns."""
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not num_cols:
        st.info("No numeric columns found for distribution analysis.")
        return

    selected = st.multiselect("Select numeric columns to visualize", num_cols, default=num_cols[:3], key="num_analysis")

    if not selected:
        return

    for col in selected:
        with st.expander(f"📈 {col}", expanded=True):
            c1, c2 = st.columns(2)
            with c1:
                fig = px.histogram(df, x=col, marginal="box", title=f"Distribution of {col}", color_discrete_sequence=["#636EFA"])
                fig.update_layout(height=350, margin=dict(l=0, r=0, t=40, b=0))
                st.plotly_chart(fig, use_container_width=True)
            with c2:
                stats = df[col].describe()
                st.dataframe(stats.to_frame().T, use_container_width=True)
                skew = round(float(df[col].skew()), 3) if df[col].notna().sum() > 2 else "N/A"
                kurt = round(float(df[col].kurtosis()), 3) if df[col].notna().sum() > 3 else "N/A"
                st.markdown(f"**Skewness:** {skew} &nbsp; | &nbsp; **Kurtosis:** {kurt}")


def render_correlation_matrix(df: pd.DataFrame):
    """Show correlation heatmap for numeric columns."""
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if len(num_cols) < 2:
        st.info("Need at least 2 numeric columns for correlation analysis.")
        return

    corr = df[num_cols].corr()
    fig = px.imshow(
        corr,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Correlation Matrix",
    )
    fig.update_layout(height=max(400, len(num_cols) * 40), margin=dict(l=0, r=0, t=40, b=0))
    st.plotly_chart(fig, use_container_width=True)
