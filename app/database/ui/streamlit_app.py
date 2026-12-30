
import sys
from pathlib import Path

# ==========================================
# PROJECT ROOT CONFIGURATION
# ==========================================

# streamlit_app.py is located at:
# app/database/ui/streamlit_app.py

PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Add project root to Python's import path
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==========================================
# IMPORTS
# ==========================================

import streamlit as st
import pandas as pd

from io import BytesIO

from app.agent.test_gemini import process_question

from app.database.pandas_to_mysql import (
    upload_uploaded_file,
    get_table_data,
    inspect_table,
    generate_table_name,
    table_exists,
    get_last_upload_error
)

from app.database.table_manager import (
    list_tables,
    delete_table
)


# ==========================================
# APPLICATION CONSTANTS
# ==========================================

MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="QueryPilot AI",
    page_icon="🤖",
    layout="wide"
)


# ==========================================
# APPLICATION HEADER
# ==========================================

st.title("🤖 QueryPilot AI")

st.subheader(
    "Ask questions about your database in simple English."
)

st.write(
    "QueryPilot AI converts natural language into SQL queries "
    "and retrieves answers directly from your database."
)

st.divider()


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("QueryPilot AI")

    st.write(
        "An AI-powered Natural Language to SQL application."
    )

    st.divider()

    st.subheader("Features")

    st.write("📂 Upload CSV and Excel datasets")
    st.write("🗄️ Store datasets in MySQL")
    st.write("🤖 Generate SQL using Gemini AI")
    st.write("🛡️ Validate generated SQL queries")
    st.write("📊 View query results")
    st.write("🔍 Inspect dataset structure")
    st.write("📥 Download query results")

    st.divider()

    st.caption(
        "Built with Python, MySQL, Gemini and Streamlit."
    )


# ==========================================
# SECTION 1: UPLOAD DATASET
# ==========================================

st.header("📂 Upload Your Dataset")

st.caption(
    f"Supported formats: CSV, XLSX and XLS | "
    f"Maximum file size: {MAX_FILE_SIZE_MB} MB"
)

uploaded_file = st.file_uploader(
    "Choose a CSV or Excel file",
    type=["csv", "xlsx", "xls"],
    max_upload_size=MAX_FILE_SIZE_MB
)


if st.button(
    "Upload Dataset",
    type="primary"
):

    if uploaded_file is None:

        st.warning(
            "Please select a dataset first."
        )

    elif uploaded_file.size > MAX_FILE_SIZE_BYTES:

        st.error(
            f"File size exceeds the maximum allowed limit "
            f"of {MAX_FILE_SIZE_MB} MB. "
            "Please upload a smaller file."
        )

    else:

        table_name = generate_table_name(
            uploaded_file.name
        )

        exists = table_exists(table_name)

        if exists is None:

            error_message = get_last_upload_error()

            st.error(
                error_message
                if error_message
                else "Unable to check the database. "
                     "Please check your MySQL connection."
            )

        elif exists:

            st.error(
                f"Dataset '{table_name}' already exists. "
                "Your existing data has not been modified."
            )

        else:

            with st.spinner(
                "Uploading and validating your dataset..."
            ):

                success = upload_uploaded_file(
                    uploaded_file
                )

            if success:

                st.success(
                    f"Dataset uploaded successfully as '{success}'!"
                )

                st.info(
                    "Your dataset is now available in the "
                    "Dataset Details section below."
                )

            else:

                error_message = get_last_upload_error()

                st.error(
                    error_message
                    if error_message
                    else "Dataset upload failed. Please try again."
                )


st.divider()


# ==========================================
# SECTION 2: AVAILABLE DATABASE TABLES
# ==========================================

st.header("🗄️ Available Datasets")

tables = list_tables()

if "pending_delete_table" not in st.session_state:

    st.session_state.pending_delete_table = None


if tables:

    st.write(
        "The following datasets are currently available "
        "in your database."
    )

    for table in tables:

        col1, col2 = st.columns([8, 1])

        with col1:

            st.write(
                f"📄 **{table}**"
            )

        with col2:

            if st.button(
                "🗑️",
                key=f"delete_{table}",
                help=f"Delete {table}"
            ):

                st.session_state.pending_delete_table = table

        # Confirmation before deletion
        if st.session_state.pending_delete_table == table:

            st.warning(
                f"Are you sure you want to delete "
                f"the dataset '{table}'? "
                "This action cannot be undone."
            )

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:

                if st.button(
                    "Yes, Delete",
                    key=f"confirm_{table}",
                    type="primary"
                ):

                    deleted = delete_table(table)

                    if deleted:

                        st.success(
                            f"Dataset '{table}' deleted successfully."
                        )

                    else:

                        st.error(
                            f"Unable to delete dataset '{table}'."
                        )

                    st.session_state.pending_delete_table = None

                    st.rerun()

            with cancel_col:

                if st.button(
                    "Cancel",
                    key=f"cancel_{table}"
                ):

                    st.session_state.pending_delete_table = None

                    st.rerun()

else:

    st.info(
        "No datasets available. Upload a dataset to get started."
    )


st.divider()


# ==========================================
# SECTION 3: DATASET DETAILS
# ==========================================

st.header("🔍 Dataset Details")

st.write(
    "Select an uploaded dataset to explore its records, "
    "column structure and missing values."
)

available_tables = list_tables()

if available_tables:

    selected_table = st.selectbox(
        "Select a dataset",
        options=available_tables,
        key="dataset_details_selection"
    )

    if st.button(
        "View Dataset Details",
        type="primary"
    ):

        with st.spinner(
            "Loading dataset information..."
        ):

            df = get_table_data(selected_table)

            schema = inspect_table(selected_table)

        if df is None:

            st.error(
                "Unable to retrieve dataset records."
            )

        elif schema is None:

            st.error(
                "Unable to retrieve dataset schema."
            )

        else:

            st.success(
                f"Successfully loaded details for '{selected_table}'."
            )

            # DATASET SUMMARY

            st.subheader("Dataset Summary")

            total_rows = len(df)
            total_columns = len(df.columns)

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    "Total Rows",
                    f"{total_rows:,}"
                )

            with col2:

                st.metric(
                    "Total Columns",
                    total_columns
                )

            # DATASET PREVIEW

            st.subheader("Dataset Preview")

            st.caption(
                "Showing the first 10 records."
            )

            st.dataframe(
                df.head(10),
                width="stretch"
            )

            # COLUMN SCHEMA

            st.subheader("Column Information")

            schema_records = []

            for column_name, details in schema.items():

                schema_records.append({

                    "Column Name": column_name,

                    "Data Type": details["type"],

                    "Nullable": details["nullable"],

                    "Key": details["key"],

                    "Default": details["default"]

                })

            schema_df = pd.DataFrame(
                schema_records
            )

            st.dataframe(
                schema_df,
                width="stretch",
                hide_index=True
            )

            # MISSING VALUE ANALYSIS

            st.subheader("Missing Value Analysis")

            missing_counts = df.isnull().sum()

            missing_percentage = (
                missing_counts / total_rows
            ) * 100

            missing_df = pd.DataFrame({

                "Column Name": df.columns,

                "Missing Values": missing_counts.values,

                "Missing Percentage": missing_percentage.values

            })

            missing_df["Missing Percentage"] = (
                missing_df["Missing Percentage"].round(2)
            )

            st.dataframe(
                missing_df,
                width="stretch",
                hide_index=True
            )

            # MISSING VALUE SUMMARY

            total_missing = int(
                missing_counts.sum()
            )

            columns_with_missing = int(
                (missing_counts > 0).sum()
            )

            summary_col1, summary_col2 = st.columns(2)

            with summary_col1:

                st.metric(
                    "Total Missing Values",
                    f"{total_missing:,}"
                )

            with summary_col2:

                st.metric(
                    "Columns With Missing Values",
                    columns_with_missing
                )

            if total_missing == 0:

                st.success(
                    "No missing values found in this dataset."
                )

            else:

                st.warning(
                    "This dataset contains missing values. "
                    "Review the analysis above."
                )

else:

    st.info(
        "Upload a dataset first to view its details."
    )


st.divider()


# ==========================================
# SECTION 4: ASK YOUR DATABASE
# ==========================================

st.header("💬 Ask Your Database")

st.write(
    "Enter your question in simple English. "
    "QueryPilot AI will generate the corresponding SQL query."
)

user_question = st.text_input(
    "Enter your question",
    placeholder="Example: Show employees earning more than 50000"
)


# ==========================================
# SECTION 5: GENERATE SQL AND EXECUTE QUERY
# ==========================================

if st.button(
    "Generate SQL and Run Query",
    type="primary"
):

    if not user_question.strip():

        st.warning(
            "Please enter a question first."
        )

    elif not list_tables():

        st.warning(
            "No datasets are available. Upload a dataset first."
        )

    else:

        with st.spinner(
            "Generating and executing SQL query..."
        ):

            try:

                result = process_question(
                    user_question
                )

                # CHECK RESPONSE

                if not result:

                    st.error(
                        "Unable to process your question."
                    )

                # CHECK SUCCESS STATUS

                elif not result.get("success", False):

                    st.error(
                        result.get(
                            "error",
                            "Unable to generate or execute the SQL query."
                        )
                    )

                    # Display SQL if it was generated
                    if result.get("sql"):

                        st.subheader(
                            "Generated SQL Query"
                        )

                        st.code(
                            result["sql"],
                            language="sql"
                        )

                else:

                    # DISPLAY GENERATED SQL

                    st.subheader(
                        "Generated SQL Query"
                    )

                    st.code(
                        result["sql"],
                        language="sql"
                    )

                    # DISPLAY QUERY RESULTS

                    st.subheader(
                        "Query Results"
                    )

                    # IMPORTANT:
                    # test_gemini.py returns query results
                    # using the key "result", NOT "data".

                    query_df = result.get("result")

                    if query_df is None:

                        st.info(
                            "The query executed but returned no result data."
                        )

                    else:

                        # Ensure the result is a DataFrame
                        if not isinstance(query_df, pd.DataFrame):

                            query_df = pd.DataFrame(query_df)

                        if query_df.empty:

                            st.info(
                                "The query executed successfully "
                                "but returned no records."
                            )

                        else:

                            st.dataframe(
                                query_df,
                                width="stretch"
                            )

                            st.success(
                                f"Query executed successfully. "
                                f"Rows returned: {len(query_df)}"
                            )

                            # DOWNLOAD QUERY RESULTS

                            st.subheader(
                                "📥 Download Query Results"
                            )

                            download_col1, download_col2 = st.columns(2)

                            # CSV DOWNLOAD

                            with download_col1:

                                csv_data = query_df.to_csv(
                                    index=False
                                ).encode("utf-8-sig")

                                st.download_button(
                                    label="📥 Download CSV",
                                    data=csv_data,
                                    file_name="query_results.csv",
                                    mime="text/csv"
                                )

                            # EXCEL DOWNLOAD

                            with download_col2:

                                excel_buffer = BytesIO()

                                with pd.ExcelWriter(
                                    excel_buffer,
                                    engine="openpyxl"
                                ) as writer:

                                    query_df.to_excel(
                                        writer,
                                        index=False,
                                        sheet_name="Query Results"
                                    )

                                st.download_button(
                                    label="📥 Download Excel",
                                    data=excel_buffer.getvalue(),
                                    file_name="query_results.xlsx",
                                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                                )

            except Exception as error:

                st.error(
                    f"An error occurred while processing "
                    f"your question: {error}"
                )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "QueryPilot AI | Natural Language to SQL Application"
)
