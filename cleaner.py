"""
Data Cleaning Module
Provides functions for cleaning data: handling missing values, duplicates, whitespace,
data type fixes, outlier removal, column name standardization, and inconsistent values.
"""

import pandas as pd
import numpy as np
import streamlit as st


# ── Missing Values ──────────────────────────────────────────────────────────

def show_missing_values_ui(df: pd.DataFrame) -> pd.DataFrame:
    """Interactive UI for handling missing values. Returns cleaned DataFrame."""
    missing = df.isnull().sum()
    missing = missing[missing > 0]

    if missing.empty:
        st.success("✅ No missing values found!")
        return df

    st.markdown("##### 🔍 Rows with Missing Values")
    rows_with_missing = df[df.isnull().any(axis=1)]

    # Highlight missing cells by replacing NaN with a visible marker for display
    display_df = rows_with_missing.copy()
    missing_mask = display_df.isnull()
    display_df = display_df.fillna("⚠️ MISSING")

    # Use column_config to show it cleanly
    st.dataframe(
        display_df,
        use_container_width=True,
        height=min(400, 40 + len(rows_with_missing) * 35),
    )

    # Show which columns have missing values in these rows
    missing_cols_summary = missing_mask.sum()
    missing_cols_summary = missing_cols_summary[missing_cols_summary > 0]
    if not missing_cols_summary.empty:
        st.caption("⚠️ Columns with missing values: " + ", ".join([f"`{col}` ({count})" for col, count in missing_cols_summary.items()]))

    st.markdown(f"**{len(rows_with_missing)}** rows and **{len(missing)}** columns have missing values.")

    st.markdown("---")
    st.markdown("##### ⚙️ Choose How to Handle Missing Values")

    strategy = st.radio(
        "Apply strategy:",
        [
            "Per-column (choose individually)",
            "Delete all rows with any missing value",
            "Delete columns with missing values",
        ],
        key="missing_strategy",
    )

    if strategy == "Delete all rows with any missing value":
        if st.button("🗑️ Delete rows with missing values", key="del_missing_rows"):
            before = len(df)
            df = df.dropna()
            st.success(f"Deleted {before - len(df)} rows. {len(df)} rows remaining.")
            return df

    elif strategy == "Delete columns with missing values":
        cols_to_drop = st.multiselect(
            "Select columns to delete:",
            missing.index.tolist(),
            default=missing.index.tolist(),
            key="cols_to_drop_missing",
        )
        if cols_to_drop and st.button("🗑️ Delete selected columns", key="del_missing_cols"):
            df = df.drop(columns=cols_to_drop)
            st.success(f"Deleted {len(cols_to_drop)} columns.")
            return df

    else:  # Per-column
        changes_made = False
        for col in missing.index:
            with st.expander(f"📌 `{col}` — {int(missing[col])} missing ({missing[col] / len(df) * 100:.1f}%)", expanded=False):
                is_numeric = pd.api.types.is_numeric_dtype(df[col])

                if is_numeric:
                    options = [
                        "Skip (do nothing)",
                        "Delete rows with missing values in this column",
                        "Fill with custom value",
                        "Fill with mean",
                        "Fill with median",
                        "Fill with mode (most frequent)",
                        "Forward fill",
                        "Backward fill",
                    ]
                else:
                    options = [
                        "Skip (do nothing)",
                        "Delete rows with missing values in this column",
                        "Fill with custom value",
                        "Fill with mode (most frequent)",
                        "Forward fill",
                        "Backward fill",
                    ]

                choice = st.selectbox(f"Strategy for `{col}`:", options, key=f"fill_{col}")

                if choice == "Fill with custom value":
                    custom_val = st.text_input(f"Enter value for `{col}`:", key=f"custom_{col}")
                    if custom_val and st.button(f"Apply to `{col}`", key=f"apply_custom_{col}"):
                        if is_numeric:
                            try:
                                custom_val = float(custom_val)
                            except ValueError:
                                pass
                        df[col] = df[col].fillna(custom_val)
                        st.success(f"Filled {int(missing[col])} missing values in `{col}` with `{custom_val}`.")
                        changes_made = True

                elif choice == "Fill with mean" and is_numeric:
                    mean_val = round(df[col].mean(), 4)
                    st.info(f"Mean value: **{mean_val}**")
                    if st.button(f"Fill `{col}` with mean", key=f"apply_mean_{col}"):
                        df[col] = df[col].fillna(mean_val)
                        st.success(f"Filled with mean ({mean_val}).")
                        changes_made = True

                elif choice == "Fill with median" and is_numeric:
                    median_val = round(df[col].median(), 4)
                    st.info(f"Median value: **{median_val}**")
                    if st.button(f"Fill `{col}` with median", key=f"apply_median_{col}"):
                        df[col] = df[col].fillna(median_val)
                        st.success(f"Filled with median ({median_val}).")
                        changes_made = True

                elif choice == "Fill with mode (most frequent)":
                    mode_val = df[col].mode()
                    if len(mode_val) > 0:
                        mode_val = mode_val.iloc[0]
                        st.info(f"Most frequent value: **{mode_val}**")
                        if st.button(f"Fill `{col}` with mode", key=f"apply_mode_{col}"):
                            df[col] = df[col].fillna(mode_val)
                            st.success(f"Filled with mode ({mode_val}).")
                            changes_made = True

                elif choice == "Forward fill":
                    if st.button(f"Forward fill `{col}`", key=f"apply_ffill_{col}"):
                        df[col] = df[col].ffill()
                        st.success(f"Forward filled `{col}`.")
                        changes_made = True

                elif choice == "Backward fill":
                    if st.button(f"Backward fill `{col}`", key=f"apply_bfill_{col}"):
                        df[col] = df[col].bfill()
                        st.success(f"Backward filled `{col}`.")
                        changes_made = True

                elif choice == "Delete rows with missing values in this column":
                    if st.button(f"Delete rows missing `{col}`", key=f"apply_del_{col}"):
                        before = len(df)
                        df = df.dropna(subset=[col])
                        st.success(f"Deleted {before - len(df)} rows.")
                        changes_made = True

        if changes_made:
            st.rerun()

    return df


# ── Duplicate Rows ──────────────────────────────────────────────────────────

def show_duplicates_ui(df: pd.DataFrame) -> pd.DataFrame:
    """Interactive UI for handling duplicate rows."""
    dup_count = df.duplicated().sum()

    if dup_count == 0:
        st.success("✅ No duplicate rows found!")
        return df

    st.warning(f"⚠️ Found **{dup_count}** duplicate rows.")

    st.markdown("##### 🔍 Duplicate Rows Preview")
    dups = df[df.duplicated(keep=False)].sort_values(by=df.columns.tolist())
    st.dataframe(dups, use_container_width=True, height=min(400, 40 + len(dups) * 35))

    keep_option = st.radio(
        "Which duplicate to keep?",
        ["first", "last", "none (delete all duplicates)"],
        key="dup_keep",
    )
    keep_val = keep_option if keep_option != "none (delete all duplicates)" else False

    subset_cols = st.multiselect(
        "Check duplicates based on specific columns (leave empty for all):",
        df.columns.tolist(),
        key="dup_subset",
    )

    if st.button("🗑️ Remove Duplicates", key="remove_dups"):
        before = len(df)
        subset = subset_cols if subset_cols else None
        df = df.drop_duplicates(keep=keep_val, subset=subset)
        st.success(f"Removed {before - len(df)} duplicate rows. {len(df)} rows remaining.")

    return df


# ── Whitespace Trimming ────────────────────────────────────────────────────

def show_whitespace_ui(df: pd.DataFrame) -> pd.DataFrame:
    """Interactive UI for trimming whitespace from text columns."""
    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()

    if not text_cols:
        st.info("No text columns found.")
        return df

    ws_cols = {}
    for col in text_cols:
        stripped = df[col].dropna().astype(str).str.strip()
        original = df[col].dropna().astype(str)
        diff = int((stripped != original).sum())
        if diff > 0:
            ws_cols[col] = diff

    if not ws_cols:
        st.success("✅ No whitespace issues found!")
        return df

    st.warning(f"⚠️ Found whitespace issues in **{len(ws_cols)}** columns.")
    for col, count in ws_cols.items():
        st.markdown(f"- `{col}`: **{count}** values with leading/trailing whitespace")

    if st.button("✂️ Trim All Whitespace", key="trim_ws"):
        for col in ws_cols:
            df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace("nan", np.nan)
        st.success(f"Trimmed whitespace in {len(ws_cols)} columns.")

    return df


# ── Data Type Fixes ─────────────────────────────────────────────────────────

def show_datatype_ui(df: pd.DataFrame) -> pd.DataFrame:
    """Interactive UI for fixing data types (numbers stored as text)."""
    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    candidates = []

    for col in text_cols:
        non_null = df[col].dropna()
        if len(non_null) == 0:
            continue
        try:
            converted = pd.to_numeric(non_null, errors="coerce")
            success_rate = converted.notna().sum() / len(non_null)
            if success_rate > 0.8:
                candidates.append({
                    "column": col,
                    "success_rate": round(success_rate * 100, 1),
                    "failed": int(len(non_null) - converted.notna().sum()),
                })
        except Exception:
            pass

    if not candidates:
        st.success("✅ No data type issues detected!")
        return df

    st.warning(f"⚠️ Found **{len(candidates)}** columns that look numeric but are stored as text.")

    for item in candidates:
        col = item["column"]
        with st.expander(f"🔢 `{col}` — {item['success_rate']}% convertible ({item['failed']} would become NaN)"):
            st.dataframe(df[[col]].head(10), use_container_width=True)
            if st.button(f"Convert `{col}` to numeric", key=f"convert_{col}"):
                df[col] = pd.to_numeric(df[col], errors="coerce")
                st.success(f"Converted `{col}` to numeric.")

    return df


# ── Column Name Standardization ────────────────────────────────────────────

def show_column_names_ui(df: pd.DataFrame) -> pd.DataFrame:
    """Interactive UI for standardizing column names."""
    issues = []
    for col in df.columns:
        problems = []
        if col != col.strip():
            problems.append("whitespace")
        if " " in col.strip():
            problems.append("spaces")
        if col != col.lower():
            problems.append("mixed case")
        if problems:
            issues.append((col, problems))

    if not issues:
        st.success("✅ Column names look clean!")
        return df

    st.warning(f"⚠️ Found issues in **{len(issues)}** column names.")

    preview = {}
    for col, _ in issues:
        new_name = col.strip().lower().replace(" ", "_").replace("-", "_")
        # collapse multiple underscores
        while "__" in new_name:
            new_name = new_name.replace("__", "_")
        preview[col] = new_name

    preview_df = pd.DataFrame([
        {"Current Name": k, "Proposed Name": v}
        for k, v in preview.items()
    ])
    st.dataframe(preview_df, use_container_width=True, hide_index=True)

    if st.button("✏️ Standardize Column Names", key="std_cols"):
        df = df.rename(columns=preview)
        st.success(f"Renamed {len(preview)} columns.")

    return df


# ── Inconsistent Values ────────────────────────────────────────────────────

def show_inconsistent_values_ui(df: pd.DataFrame) -> pd.DataFrame:
    """Interactive UI for fixing inconsistent casing in text values."""
    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    case_issues = {}

    for col in text_cols:
        vals = df[col].dropna().astype(str)
        if vals.empty:
            continue
        lower_unique = vals.str.lower().nunique()
        actual_unique = vals.nunique()
        if lower_unique < actual_unique and actual_unique <= 100:
            groups = {}
            for val in vals.unique():
                key = val.strip().lower()
                if key not in groups:
                    groups[key] = []
                groups[key].append(val)
            inconsistent = {k: v for k, v in groups.items() if len(v) > 1}
            if inconsistent:
                case_issues[col] = inconsistent

    if not case_issues:
        st.success("✅ No inconsistent values detected!")
        return df

    st.warning(f"⚠️ Found inconsistent values in **{len(case_issues)}** columns.")

    for col, groups in case_issues.items():
        with st.expander(f"🔤 `{col}` — {len(groups)} inconsistent groups"):
            for key, variants in groups.items():
                st.markdown(f"**Variants:** {', '.join([f'`{v}`' for v in variants])}")
                target = st.selectbox(
                    f"Standardize to:",
                    variants + [variants[0].title(), variants[0].upper(), variants[0].lower()],
                    key=f"case_{col}_{key}",
                )
                if st.button(f"Apply `{target}` for group `{key}`", key=f"apply_case_{col}_{key}"):
                    for v in variants:
                        df[col] = df[col].replace(v, target)
                    st.success(f"Standardized {len(variants)} variants to `{target}`.")

    return df


# ── Outlier Removal ─────────────────────────────────────────────────────────

def show_outliers_ui(df: pd.DataFrame) -> pd.DataFrame:
    """Interactive UI for detecting and removing outliers (IQR method)."""
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    if not num_cols:
        st.info("No numeric columns found for outlier detection.")
        return df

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
        outlier_mask = (series < lower) | (series > upper)
        count = int(outlier_mask.sum())
        if count > 0:
            outlier_info[col] = {
                "count": count,
                "lower": round(float(lower), 2),
                "upper": round(float(upper), 2),
                "indices": series[outlier_mask].index.tolist(),
            }

    if not outlier_info:
        st.success("✅ No outliers detected (IQR method)!")
        return df

    st.warning(f"⚠️ Found outliers in **{len(outlier_info)}** columns.")

    for col, info in outlier_info.items():
        with st.expander(f"📊 `{col}` — {info['count']} outliers (bounds: {info['lower']} to {info['upper']})"):
            outlier_rows = df.loc[info["indices"][:20], [col]]
            st.dataframe(outlier_rows, use_container_width=True)

            action = st.radio(
                f"Action for `{col}` outliers:",
                ["Skip", "Delete outlier rows", "Cap to bounds (winsorize)"],
                key=f"outlier_action_{col}",
            )

            if action == "Delete outlier rows":
                if st.button(f"Delete outliers in `{col}`", key=f"del_outlier_{col}"):
                    before = len(df)
                    df = df[~df.index.isin(info["indices"])]
                    st.success(f"Deleted {before - len(df)} outlier rows.")

            elif action == "Cap to bounds (winsorize)":
                if st.button(f"Cap outliers in `{col}`", key=f"cap_outlier_{col}"):
                    df[col] = df[col].clip(lower=info["lower"], upper=info["upper"])
                    st.success(f"Capped {info['count']} values to [{info['lower']}, {info['upper']}].")

    return df
