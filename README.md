# 🧹 DataScrub Pro

**Interactive Data Cleaning & Analysis App** — Upload your messy CSV/Excel files and clean them with a few clicks.

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red)
![License](https://img.shields.io/badge/License-MIT-green)

## ✨ Features

- **📊 Smart Analysis** — Instant summary stats, distributions, correlations, and data quality reports
- **❌ Missing Values** — Fill with mean/median/mode/custom value, forward/backward fill, or delete
- **🔁 Duplicate Removal** — Detect and remove duplicate rows with flexible keep options
- **✂️ Whitespace Trimming** — Auto-detect and trim leading/trailing whitespace
- **🔢 Data Type Fixes** — Convert numbers stored as text to proper numeric types
- **📛 Column Standardization** — Clean up column names to `snake_case`
- **🔤 Inconsistent Values** — Fix casing issues (Yes/yes/YES → standardized)
- **📊 Outlier Detection** — IQR-based detection with delete or cap (winsorize) options
- **📥 Export** — Download cleaned data as CSV or Excel with a cleaning summary

## 🚀 Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 📸 How It Works

1. **Upload** a CSV or Excel file from the sidebar
2. **Analyze** your data in the Overview tab
3. **Review** issues in the Data Quality Report
4. **Clean** using the interactive cleaning tools
5. **Download** your cleaned data

## 🛠️ Tech Stack

- [Streamlit](https://streamlit.io/) — UI Framework
- [Pandas](https://pandas.pydata.org/) — Data Processing
- [Plotly](https://plotly.com/) — Interactive Charts
- [NumPy](https://numpy.org/) & [SciPy](https://scipy.org/) — Statistical Analysis

## 📄 License

MIT License — feel free to use and modify!
