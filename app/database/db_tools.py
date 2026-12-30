
import re

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import engine

from app.database.pandas_to_mysql import (
    inspect_table,
    get_table_data,
    query_table
)


# ==========================================
# FUNCTION 1: GET TABLE SCHEMA
# ==========================================

def get_schema(table_name):
    return inspect_table(table_name)


# ==========================================
# FUNCTION 2: GET TABLE DATA
# ==========================================

def get_data(table_name):
    return get_table_data(table_name)


# ==========================================
# FUNCTION 3: RUN QUERY ON A TABLE
# ==========================================

def run_query(
    table_name,
    columns="*",
    condition=None,
    params=None
):

    return query_table(
        table_name,
        columns=columns,
        condition=condition,
        params=params
    )


# ==========================================
# FUNCTION 4: LIST ALL DATABASE TABLES
# ==========================================

def list_tables():

    try:

        query = text("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = DATABASE()
            ORDER BY table_name
        """)

        with engine.connect() as connection:

            result = connection.execute(query)

            tables = [
                row[0]
                for row in result.fetchall()
            ]

            return tables

    except SQLAlchemyError as error:

        print("Error while listing tables!")
        print(error)

        return None


# ==========================================
# FUNCTION 5: GET ALL DATABASE SCHEMAS
# ==========================================

def get_all_schemas():

    tables = list_tables()

    if not tables:

        print("No tables found!")

        return None

    all_schemas = {}

    for table in tables:

        print(f"\nInspecting table: {table}")

        schema = get_schema(table)

        if schema:

            all_schemas[table] = schema

    return all_schemas


# ==========================================
# FUNCTION 6: CONVERT SCHEMAS INTO TEXT
# ==========================================

def get_schema_text():

    all_schemas = get_all_schemas()

    if not all_schemas:
        return ""

    schema_text = ""

    for table_name, columns in all_schemas.items():

        schema_text += f"\nTable: {table_name}\n"
        schema_text += "Columns:\n"

        for column_name, details in columns.items():

            schema_text += (
                f"- {column_name}: "
                f"Type={details['type']}, "
                f"Nullable={details['nullable']}, "
                f"Key={details['key']}, "
                f"Default={details['default']}\n"
            )

    return schema_text


# ==========================================
# FUNCTION 7: DELETE DATABASE TABLE
# ==========================================

def delete_table(table_name):

    try:

        # Validate table name
        if not isinstance(table_name, str) or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]{0,63}",
            table_name
        ):

            return False, "Invalid table name!"

        # Check existing tables
        available_tables = list_tables()

        if available_tables is None:

            return False, "Could not retrieve database tables!"

        if table_name not in available_tables:

            return False, "Selected dataset does not exist!"

        # Delete selected table
        with engine.begin() as connection:

            connection.execute(
                text(f"DROP TABLE `{table_name}`")
            )

        return True, (
            f"Dataset '{table_name}' deleted successfully!"
        )

    except SQLAlchemyError as error:

        print("Error deleting dataset:", error)

        return False, "Unable to delete the selected dataset."


