"""
DataScrub Pro — Interactive Data Cleaning & Analysis App
Main Streamlit application file.
"""

import streamlit as st
import pandas as pd
import numpy as np
import io
from analyzer import (
    get_data_overview,
    get_column_details,
    detect_issues,
    render_overview_metrics,
    render_data_quality_chart,
    render_numeric_analysis,
    render_correlation_matrix,
)
from cleaner import (
    show_missing_values_ui,
    show_duplicates_ui,
    show_whitespace_ui,
    show_datatype_ui,
    show_column_names_ui,
    show_inconsistent_values_ui,
    show_outliers_ui,
)


# ── Page Config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="DataScrub Pro",
    page_icon="🧹",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────────

st.markdown("""
<style>
    /* Main header */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .main-header h1 {
        margin: 0;
        font-size: 2.5rem;
    }
    .main-header p {
        margin: 0.5rem 0 0 0;
        font-size: 1.1rem;
        opacity: 0.9;
    }

    /* Issue cards */
    .issue-card {
        background: #fff3cd;
        border-left: 4px solid #ffc107;
        padding: 1rem;
        border-radius: 0 8px 8px 0;
        margin: 0.5rem 0;
    }
    .clean-card {
        background: #d4edda;
        border-left: 4px solid #28a745;
        padding: 1rem;
        border-radius: 0 8px 8px 0;
        margin: 0.5rem 0;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 10px 20px;
    }

    /* Metric styling */
    [data-testid="stMetric"] {
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 8px;
        padding: 1rem;
    }

    div[data-testid="stFileUploader"] > div {
        border: 2px dashed #667eea;
        border-radius: 12px;
        padding: 1rem;
    }
</style>
""", unsafe_allow_html=True)


# ── Session State ───────────────────────────────────────────────────────────

if "df_original" not in st.session_state:
    st.session_state.df_original = None
if "df_working" not in st.session_state:
    st.session_state.df_working = None
if "file_name" not in st.session_state:
    st.session_state.file_name = None
if "cleaning_log" not in st.session_state:
    st.session_state.cleaning_log = []


def reset_state():
    """Reset all session state."""
    st.session_state.df_original = None
    st.session_state.df_working = None
    st.session_state.file_name = None
    st.session_state.cleaning_log = []


def log_action(action: str):
    """Log a cleaning action."""
    st.session_state.cleaning_log.append(action)


# ── Header ──────────────────────────────────────────────────────────────────

st.markdown("""
<div class="main-header">
    <h1>🧹 DataScrub Pro</h1>
    <p>Upload • Analyze • Clean • Download — Your interactive data cleaning assistant</p>
</div>
""", unsafe_allow_html=True)


# ── Sidebar ─────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 📁 Upload Data")

    uploaded_file = st.file_uploader(
        "Drop your CSV or Excel file here",
        type=["csv", "xlsx", "xls"],
        help="Supports CSV, XLSX, and XLS files up to 200MB",
    )

    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith(".csv"):
                # Try to detect encoding and separator
                encoding = st.selectbox("Encoding", ["utf-8", "latin-1", "cp1252", "iso-8859-1"], key="encoding")
                separator = st.selectbox("Separator", [",", ";", "\\t", "|"], key="separator")
                sep = "\t" if separator == "\\t" else separator
                df = pd.read_csv(uploaded_file, encoding=encoding, sep=sep)
            else:
                sheet_names = pd.ExcelFile(uploaded_file).sheet_names
                if len(sheet_names) > 1:
                    sheet = st.selectbox("Select Sheet", sheet_names, key="sheet")
                else:
                    sheet = sheet_names[0]
                df = pd.read_excel(uploaded_file, sheet_name=sheet)

            # Store in session
            if st.session_state.file_name != uploaded_file.name:
                st.session_state.df_original = df.copy()
                st.session_state.df_working = df.copy()
                st.session_state.file_name = uploaded_file.name
                st.session_state.cleaning_log = []

        except Exception as e:
            st.error(f"Error reading file: {e}")

    st.markdown("---")

    # Show cleaning log
    if st.session_state.cleaning_log:
        st.markdown("## 📝 Cleaning Log")
        for i, action in enumerate(st.session_state.cleaning_log, 1):
            st.markdown(f"{i}. {action}")

    # Reset & Undo
    if st.session_state.df_working is not None:
        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Reset to Original", use_container_width=True):
                st.session_state.df_working = st.session_state.df_original.copy()
                st.session_state.cleaning_log = []
                st.rerun()
        with col2:
            if st.button("🗑️ Clear All", use_container_width=True):
                reset_state()
                st.rerun()


# ── Main Content ────────────────────────────────────────────────────────────

if st.session_state.df_working is None:
    # Landing page
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        ### 📊 Analyze
        Get instant insights about your data:
        summary stats, distributions, correlations,
        and a full data quality report.
        """)
    with col2:
        st.markdown("""
        ### 🧹 Clean
        Handle missing values, duplicates,
        whitespace, data type issues, outliers,
        and inconsistent values — interactively.
        """)
    with col3:
        st.markdown("""
        ### 📥 Download
        Export your cleaned data as CSV or Excel
        with a full cleaning report of everything
        you changed.
        """)

    st.info("👈 **Upload a CSV or Excel file** from the sidebar to get started!")

else:
    df = st.session_state.df_working

    # ── Tabs ────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Overview & Analysis",
        "🩺 Data Quality Report",
        "🧹 Clean Data",
        "👀 Data Preview",
        "📥 Download",
    ])

    # ── Tab 1: Overview & Analysis ──────────────────────────────────────
    with tab1:
        st.markdown("### 📊 Data Overview")
        render_overview_metrics(df)

        st.markdown("---")

        st.markdown("### 📋 Column Details")
        col_details = get_column_details(df)
        st.dataframe(col_details, use_container_width=True, hide_index=True)

        st.markdown("---")

        render_data_quality_chart(df)

        st.markdown("---")

        st.markdown("### 📈 Numeric Distributions")
        render_numeric_analysis(df)

        st.markdown("---")

        st.markdown("### 🔗 Correlation Analysis")
        render_correlation_matrix(df)

    # ── Tab 2: Data Quality Report ──────────────────────────────────────
    with tab2:
        st.markdown("### 🩺 Data Quality Report")
        issues = detect_issues(df)

        if not issues:
            st.balloons()
            st.success("🎉 Your data looks clean! No issues detected.")
        else:
            st.warning(f"Found **{len(issues)}** categories of issues. Review them below and head to the **Clean Data** tab to fix them.")

            # Summary cards
            if "missing_values" in issues:
                info = issues["missing_values"]
                st.markdown(f"""
                <div class="issue-card">
                    <strong>❌ Missing Values:</strong> {info['count']} missing cells across {len(info['columns'])} columns, 
                    affecting {info['rows_affected']} rows
                </div>
                """, unsafe_allow_html=True)

            if "duplicate_rows" in issues:
                st.markdown(f"""
                <div class="issue-card">
                    <strong>🔁 Duplicate Rows:</strong> {issues['duplicate_rows']['count']} duplicate rows found
                </div>
                """, unsafe_allow_html=True)

            if "whitespace" in issues:
                total_ws = sum(issues["whitespace"].values())
                st.markdown(f"""
                <div class="issue-card">
                    <strong>✂️ Whitespace Issues:</strong> {total_ws} values with leading/trailing whitespace 
                    in {len(issues['whitespace'])} columns
                </div>
                """, unsafe_allow_html=True)

            if "numeric_as_text" in issues:
                st.markdown(f"""
                <div class="issue-card">
                    <strong>🔢 Type Issues:</strong> {len(issues['numeric_as_text'])} columns appear numeric 
                    but are stored as text: {', '.join(issues['numeric_as_text'])}
                </div>
                """, unsafe_allow_html=True)

            if "inconsistent_casing" in issues:
                st.markdown(f"""
                <div class="issue-card">
                    <strong>🔤 Inconsistent Values:</strong> {len(issues['inconsistent_casing'])} columns 
                    have inconsistent casing (e.g., 'Yes' vs 'yes' vs 'YES')
                </div>
                """, unsafe_allow_html=True)

            if "outliers" in issues:
                total_outliers = sum(v["count"] for v in issues["outliers"].values())
                st.markdown(f"""
                <div class="issue-card">
                    <strong>📊 Outliers:</strong> {total_outliers} outlier values detected 
                    across {len(issues['outliers'])} columns (IQR method)
                </div>
                """, unsafe_allow_html=True)

            if "column_names" in issues:
                st.markdown(f"""
                <div class="issue-card">
                    <strong>📛 Column Names:</strong> {len(issues['column_names'])} columns have 
                    non-standard names (spaces, mixed case, etc.)
                </div>
                """, unsafe_allow_html=True)

    # ── Tab 3: Clean Data ───────────────────────────────────────────────
    with tab3:
        st.markdown("### 🧹 Data Cleaning Tools")
        st.info("Use the tools below to clean your data step by step. Changes are applied to the working copy — you can always reset from the sidebar.")

        cleaning_tabs = st.tabs([
            "❌ Missing Values",
            "🔁 Duplicates",
            "✂️ Whitespace",
            "🔢 Data Types",
            "📛 Column Names",
            "🔤 Inconsistent Values",
            "📊 Outliers",
        ])

        with cleaning_tabs[0]:
            st.markdown("#### Handle Missing Values")
            st.session_state.df_working = show_missing_values_ui(st.session_state.df_working)

        with cleaning_tabs[1]:
            st.markdown("#### Remove Duplicate Rows")
            st.session_state.df_working = show_duplicates_ui(st.session_state.df_working)

        with cleaning_tabs[2]:
            st.markdown("#### Trim Whitespace")
            st.session_state.df_working = show_whitespace_ui(st.session_state.df_working)

        with cleaning_tabs[3]:
            st.markdown("#### Fix Data Types")
            st.session_state.df_working = show_datatype_ui(st.session_state.df_working)

        with cleaning_tabs[4]:
            st.markdown("#### Standardize Column Names")
            st.session_state.df_working = show_column_names_ui(st.session_state.df_working)

        with cleaning_tabs[5]:
            st.markdown("#### Fix Inconsistent Values")
            st.session_state.df_working = show_inconsistent_values_ui(st.session_state.df_working)

        with cleaning_tabs[6]:
            st.markdown("#### Detect & Handle Outliers")
            st.session_state.df_working = show_outliers_ui(st.session_state.df_working)

    # ── Tab 4: Data Preview ─────────────────────────────────────────────
    with tab4:
        st.markdown("### 👀 Data Preview")

        view_mode = st.radio(
            "View:",
            ["Working (Cleaned)", "Original", "Side by Side"],
            horizontal=True,
            key="view_mode",
        )

        if view_mode == "Working (Cleaned)":
            st.markdown(f"**Working data:** {len(df)} rows × {len(df.columns)} columns")
            st.dataframe(df, use_container_width=True, height=500)
        elif view_mode == "Original":
            orig = st.session_state.df_original
            st.markdown(f"**Original data:** {len(orig)} rows × {len(orig.columns)} columns")
            st.dataframe(orig, use_container_width=True, height=500)
        else:
            orig = st.session_state.df_original
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"**Original:** {len(orig)} rows × {len(orig.columns)} cols")
                st.dataframe(orig, use_container_width=True, height=400)
            with c2:
                st.markdown(f"**Cleaned:** {len(df)} rows × {len(df.columns)} cols")
                st.dataframe(df, use_container_width=True, height=400)

        # Changes summary
        orig = st.session_state.df_original
        st.markdown("---")
        st.markdown("### 📊 Changes Summary")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rows", f"{len(df):,}", delta=f"{len(df) - len(orig):,}")
        c2.metric("Columns", len(df.columns), delta=len(df.columns) - len(orig.columns))
        c3.metric("Missing Cells (before)", f"{int(orig.isnull().sum().sum()):,}")
        c4.metric("Missing Cells (after)", f"{int(df.isnull().sum().sum()):,}",
                   delta=f"{int(df.isnull().sum().sum()) - int(orig.isnull().sum().sum()):,}",
                   delta_color="inverse")

    # ── Tab 5: Download ─────────────────────────────────────────────────
    with tab5:
        st.markdown("### 📥 Download Cleaned Data")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### CSV Format")
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False)
            csv_data = csv_buffer.getvalue()
            st.download_button(
                label="⬇️ Download CSV",
                data=csv_data,
                file_name=f"cleaned_{st.session_state.file_name.rsplit('.', 1)[0]}.csv",
                mime="text/csv",
                use_container_width=True,
            )
            st.caption(f"Size: {len(csv_data) / 1024:.1f} KB")

        with col2:
            st.markdown("#### Excel Format")
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine="xlsxwriter") as writer:
                df.to_excel(writer, sheet_name="Cleaned Data", index=False)
                # Add a summary sheet
                summary_data = {
                    "Metric": [
                        "Original Rows", "Cleaned Rows", "Rows Removed",
                        "Original Columns", "Cleaned Columns",
                        "Missing Cells (Original)", "Missing Cells (Cleaned)",
                        "Source File",
                    ],
                    "Value": [
                        len(st.session_state.df_original),
                        len(df),
                        len(st.session_state.df_original) - len(df),
                        len(st.session_state.df_original.columns),
                        len(df.columns),
                        int(st.session_state.df_original.isnull().sum().sum()),
                        int(df.isnull().sum().sum()),
                        st.session_state.file_name,
                    ],
                }
                pd.DataFrame(summary_data).to_excel(writer, sheet_name="Cleaning Summary", index=False)
            excel_data = excel_buffer.getvalue()
            st.download_button(
                label="⬇️ Download Excel",
                data=excel_data,
                file_name=f"cleaned_{st.session_state.file_name.rsplit('.', 1)[0]}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
            st.caption(f"Size: {len(excel_data) / 1024:.1f} KB")

        st.markdown("---")
        st.markdown("#### 📋 Cleaning Report")
        orig = st.session_state.df_original
        report = f"""
## DataScrub Pro — Cleaning Report

**Source File:** {st.session_state.file_name}

### Summary
| Metric | Before | After | Change |
|--------|--------|-------|--------|
| Rows | {len(orig):,} | {len(df):,} | {len(df) - len(orig):+,} |
| Columns | {len(orig.columns)} | {len(df.columns)} | {len(df.columns) - len(orig.columns):+} |
| Missing Cells | {int(orig.isnull().sum().sum()):,} | {int(df.isnull().sum().sum()):,} | {int(df.isnull().sum().sum()) - int(orig.isnull().sum().sum()):+,} |
| Duplicate Rows | {int(orig.duplicated().sum())} | {int(df.duplicated().sum())} | {int(df.duplicated().sum()) - int(orig.duplicated().sum()):+} |
"""
        st.markdown(report)


# ── Footer ──────────────────────────────────────────────────────────────────

st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #888; padding: 1rem;'>"
    "🧹 <strong>DataScrub Pro</strong> — Built with Streamlit & Pandas"
    "</div>",
    unsafe_allow_html=True,
)
