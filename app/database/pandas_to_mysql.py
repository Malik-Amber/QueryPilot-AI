
import pandas as pd
import re

from pathlib import Path
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import engine


# ==========================================
# DATASET UPLOAD LIMITS
# ==========================================

MAX_ROWS = 100_000
MAX_COLUMNS = 100

MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


# ==========================================
# GLOBAL UPLOAD ERROR
# ==========================================

_last_upload_error = None


def set_upload_error(message):
    global _last_upload_error
    _last_upload_error = message


def get_last_upload_error():
    return _last_upload_error


# ==========================================
# FUNCTION 1: VALIDATE FILE SIZE
# ==========================================

def validate_file_size(file_size):

    if file_size > MAX_FILE_SIZE_BYTES:

        set_upload_error(
            f"File exceeds the maximum upload size of "
            f"{MAX_FILE_SIZE_MB} MB. "
            f"Your file is approximately "
            f"{file_size / (1024 * 1024):.2f} MB."
        )

        return False

    return True


# ==========================================
# FUNCTION 2: NORMALIZE COLUMN NAMES
# ==========================================

def normalize_columns(df):

    df = df.copy()

    # Check for missing column names
    if df.columns.isna().any():

        set_upload_error(
            "The dataset contains missing column names."
        )

        return None

    original_columns = [str(col) for col in df.columns]

    # Check for blank column names
    if any(col.strip() == "" for col in original_columns):

        set_upload_error(
            "The dataset contains blank column names."
        )

        return None

    # Check for unnamed columns
    if any(
        col.strip().lower().startswith("unnamed:")
        for col in original_columns
    ):

        set_upload_error(
            "The dataset contains unnamed columns. "
            "Please correct the column headers."
        )

        return None

    # Detect duplicate column names
    stripped_columns = [
        col.strip().casefold()
        for col in original_columns
    ]

    if len(stripped_columns) != len(set(stripped_columns)):

        set_upload_error(
            "The dataset contains duplicate column names."
        )

        return None

    normalized_columns = []

    for column in original_columns:

        column = column.strip().lower()

        column = re.sub(
            r"[^a-z0-9_]",
            "_",
            column
        )

        column = re.sub(
            r"_+",
            "_",
            column
        )

        column = column.strip("_")

        if not column:

            set_upload_error(
                "A column name becomes empty after normalization."
            )

            return None

        if column[0].isdigit():

            column = "col_" + column

        column = column[:64]

        normalized_columns.append(column)

    # Detect duplicates after normalization
    if len(normalized_columns) != len(set(normalized_columns)):

        set_upload_error(
            "Two or more column names become identical "
            "after normalization. Please rename them in your file."
        )

        return None

    df.columns = normalized_columns

    return df


# ==========================================
# FUNCTION 3: VALIDATE DATAFRAME
# ==========================================

def validate_dataframe(df):

    if df is None:

        set_upload_error(
            "Unable to read the uploaded dataset."
        )

        return None

    if df.empty:

        set_upload_error(
            "The uploaded file contains no data records."
        )

        return None

    if len(df.columns) == 0:

        set_upload_error(
            "The uploaded file does not contain any columns."
        )

        return None

    # Maximum row validation
    if len(df) > MAX_ROWS:

        set_upload_error(
            f"Dataset exceeds the maximum row limit of "
            f"{MAX_ROWS:,}. "
            f"Your dataset contains more than {MAX_ROWS:,} rows."
        )

        return None

    # Maximum column validation
    if len(df.columns) > MAX_COLUMNS:

        set_upload_error(
            f"Dataset exceeds the maximum column limit of "
            f"{MAX_COLUMNS}. "
            f"Your dataset contains {len(df.columns)} columns."
        )

        return None

    # Normalize column names
    df = normalize_columns(df)

    if df is None:
        return None

    # Identify completely empty columns
    empty_columns = [
        col
        for col in df.columns
        if df[col].isna().all()
    ]

    if empty_columns:

        print(
            "\nWarning: The following columns contain "
            "only missing values:"
        )

        print(empty_columns)

        print(
            "These columns will be retained in the database."
        )

    return df


# ==========================================
# FUNCTION 4: GENERATE MYSQL TABLE NAME
# ==========================================

def generate_table_name(file_name):

    table_name = Path(str(file_name)).stem.lower()

    table_name = re.sub(
        r"[^a-zA-Z0-9_]",
        "_",
        table_name
    )

    table_name = re.sub(
        r"_+",
        "_",
        table_name
    )

    table_name = table_name.strip("_")

    if not table_name:

        table_name = "uploaded_data"

    if table_name[0].isdigit():

        table_name = "table_" + table_name

    return table_name[:64]


# ==========================================
# FUNCTION 5: CHECK WHETHER TABLE EXISTS
# ==========================================

def table_exists(table_name):

    try:

        with engine.connect() as connection:

            query = text("""
                SELECT COUNT(*)
                FROM information_schema.tables
                WHERE table_schema = DATABASE()
                AND table_name = :table_name
            """)

            result = connection.execute(
                query,
                {"table_name": table_name}
            )

            return result.scalar() > 0

    except SQLAlchemyError as error:

        print(
            "Error checking existing table:",
            error
        )

        return None


# ==========================================
# FUNCTION 6: UPLOAD DATAFRAME TO MYSQL
# ==========================================

def upload_dataframe(df, table_name):

    set_upload_error(None)

    # Validate and normalize dataset
    df = validate_dataframe(df)

    if df is None:
        return None

    # Generate safe table name
    table_name = generate_table_name(table_name)

    # Check whether table already exists
    exists = table_exists(table_name)

    if exists is None:

        set_upload_error(
            "Unable to connect to MySQL or check the existing table."
        )

        return None

    if exists:

        set_upload_error(
            f"Dataset '{table_name}' already exists. "
            "Your existing data has not been modified."
        )

        return None

    # Display dataset information
    print("\nFile successfully read!")

    print("\nDataset preview:")
    print(df.head())

    print("\nColumn data types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nMissing value percentage:")

    print(
        (df.isnull().sum() / len(df)) * 100
    )

    # Upload to MySQL
    try:

        df.to_sql(
            name=table_name,
            con=engine,
            if_exists="fail",
            index=False
        )

        print(
            f"\nData uploaded successfully "
            f"to table: {table_name}"
        )

        set_upload_error(None)

        return table_name

    except ValueError:

        set_upload_error(
            f"Dataset '{table_name}' already exists. "
            "Your existing data has not been modified."
        )

        return None

    except SQLAlchemyError as error:

        print(
            "\nMySQL upload error:",
            error
        )

        set_upload_error(
            "MySQL could not store the dataset. "
            "Please check your database connection "
            "and table structure."
        )

        return None

    except Exception as error:

        print(
            "\nUnexpected upload error:",
            error
        )

        set_upload_error(
            "An unexpected error occurred while uploading the dataset."
        )

        return None


# ==========================================
# FUNCTION 7: UPLOAD STREAMLIT FILE
# ==========================================

def upload_uploaded_file(uploaded_file):

    set_upload_error(None)

    if uploaded_file is None:

        set_upload_error(
            "Please select a file first."
        )

        return None

    file_name = uploaded_file.name

    file_extension = Path(file_name).suffix.lower()

    allowed_extensions = [
        ".csv",
        ".xlsx",
        ".xls"
    ]

    if file_extension not in allowed_extensions:

        set_upload_error(
            "Unsupported file format. "
            "Please upload CSV, XLSX or XLS."
        )

        return None

    # Check file size before reading
    if not validate_file_size(uploaded_file.size):

        return None

    try:

        uploaded_file.seek(0)

        if file_extension == ".csv":

            df = pd.read_csv(
                uploaded_file,
                nrows=MAX_ROWS + 1
            )

        elif file_extension == ".xlsx":

            df = pd.read_excel(
                uploaded_file,
                engine="openpyxl",
                nrows=MAX_ROWS + 1
            )

        elif file_extension == ".xls":

            df = pd.read_excel(
                uploaded_file,
                engine="xlrd",
                nrows=MAX_ROWS + 1
            )

    except pd.errors.EmptyDataError:

        set_upload_error(
            "The CSV file is empty or contains no readable data."
        )

        return None

    except pd.errors.ParserError:

        set_upload_error(
            "The CSV file has an invalid format."
        )

        return None

    except UnicodeDecodeError:

        set_upload_error(
            "Unable to read the file encoding. "
            "Please check the CSV file encoding."
        )

        return None

    except ImportError:

        set_upload_error(
            "A required file-reading library is missing. "
            "Check your installed dependencies."
        )

        return None

    except Exception as error:

        print(
            "File reading error:",
            error
        )

        set_upload_error(
            "Unable to read the uploaded file. "
            "Please check whether the file is corrupted."
        )

        return None

    return upload_dataframe(
        df,
        file_name
    )


# ==========================================
# FUNCTION 8: UPLOAD FILE FROM LOCAL PATH
# ==========================================

def upload_file(file_path):

    set_upload_error(None)

    file_path = Path(file_path)

    if not file_path.exists():

        set_upload_error(
            "The specified file does not exist."
        )

        return None

    file_extension = file_path.suffix.lower()

    allowed_extensions = [
        ".csv",
        ".xlsx",
        ".xls"
    ]

    if file_extension not in allowed_extensions:

        set_upload_error(
            "Only CSV, XLSX and XLS files are supported."
        )

        return None

    # Check file size before reading
    if not validate_file_size(file_path.stat().st_size):

        return None

    try:

        if file_extension == ".csv":

            df = pd.read_csv(
                file_path,
                nrows=MAX_ROWS + 1
            )

        elif file_extension == ".xlsx":

            df = pd.read_excel(
                file_path,
                engine="openpyxl",
                nrows=MAX_ROWS + 1
            )

        elif file_extension == ".xls":

            df = pd.read_excel(
                file_path,
                engine="xlrd",
                nrows=MAX_ROWS + 1
            )

    except pd.errors.EmptyDataError:

        set_upload_error(
            "The CSV file is empty."
        )

        return None

    except Exception as error:

        print(
            "File reading error:",
            error
        )

        set_upload_error(
            "Unable to read the selected file."
        )

        return None

    return upload_dataframe(
        df,
        file_path.name
    )


# ==========================================
# FUNCTION 9: CSV-ONLY WRAPPER
# ==========================================

def upload_csv(file_path):

    file_path = Path(file_path)

    if file_path.suffix.lower() != ".csv":

        set_upload_error(
            "This function accepts CSV files only."
        )

        return None

    return upload_file(file_path)


# ==========================================
# FUNCTION 10: INSPECT MYSQL TABLE
# ==========================================

def inspect_table(table_name):

    if not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*",
        table_name
    ):

        print("Error: Invalid table name!")

        return None

    try:

        with engine.connect() as connection:

            query = text(
                f"SHOW FULL COLUMNS FROM `{table_name}`"
            )

            result = pd.read_sql(
                query,
                con=connection
            )

            schema = result[
                ["Field", "Type", "Null", "Key", "Default"]
            ]

            schema_dict = {}

            for _, row in schema.iterrows():

                schema_dict[row["Field"]] = {

                    "type": row["Type"],

                    "nullable": row["Null"] == "YES",

                    "key": row["Key"],

                    "default": (
                        None
                        if pd.isna(row["Default"])
                        else row["Default"]
                    )
                }

            print("\nComplete Table Schema:")

            print(schema_dict)

            return schema_dict

    except Exception as error:

        print(
            "Error while inspecting table:",
            error
        )

        return None


# ==========================================
# FUNCTION 11: RETRIEVE ALL TABLE DATA
# ==========================================

def get_table_data(table_name):

    if not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*",
        table_name
    ):

        print("Error: Invalid table name!")

        return None

    try:

        with engine.connect() as connection:

            query = text(
                f"SELECT * FROM `{table_name}`"
            )

            df = pd.read_sql(
                query,
                con=connection
            )

            print("\nTable Data:")

            print(df)

            return df

    except Exception as error:

        print(
            "Error while retrieving table data:",
            error
        )

        return None


# ==========================================
# FUNCTION 12: QUERY SELECTED DATA
# ==========================================

def query_table(
    table_name,
    columns="*",
    condition=None,
    params=None
):

    if not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*",
        table_name
    ):

        print("Error: Invalid table name!")

        return None

    try:

        with engine.connect() as connection:

            if columns == "*":

                selected_columns = "*"

            else:

                if not isinstance(
                    columns,
                    (list, tuple)
                ) or not all(
                    isinstance(col, str)
                    and re.fullmatch(
                        r"[A-Za-z_][A-Za-z0-9_]*",
                        col
                    )
                    for col in columns
                ):

                    print("Error: Invalid column name!")

                    return None

                selected_columns = ", ".join(
                    f"`{col}`"
                    for col in columns
                )

            query = (
                f"SELECT {selected_columns} "
                f"FROM `{table_name}`"
            )

            if condition:

                query += f" WHERE {condition}"

            query = text(query)

            df = pd.read_sql(
                query,
                con=connection,
                params=params or {}
            )

            print("\nQuery Results:")

            print(df)

            return df

    except Exception as error:

        print(
            "Error while querying table:",
            error
        )

        return None


# ==========================================
# MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    file_path = input(
        "Enter CSV or Excel file path: "
    )

    table_name = upload_file(file_path)

    if table_name:

        schema = inspect_table(table_name)

        if schema:

            print("\nSchema data type:")

            print(type(schema))

            print("\nColumn names:")

            print(schema.keys())

        table_data = get_table_data(table_name)

        if (
            table_data is not None
            and "name" in table_data.columns
            and "salary" in table_data.columns
        ):

            query_table(
                table_name,
                columns=["name", "salary"],
                condition="salary > :min_salary",
                params={"min_salary": 50000}
            )

    else:

        print(
            "\nUpload failed:",
            get_last_upload_error()
        )
