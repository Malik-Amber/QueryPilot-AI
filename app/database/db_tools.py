
# Import SQLAlchemy text function.
from sqlalchemy import text

# Import database connection.
from app.database.connection import engine

# Import existing database functions.
from app.database.pandas_to_mysql import (
    inspect_table,
    get_table_data,
    query_table
)


# FUNCTION 1: GET TABLE SCHEMA
def get_schema(table_name):

    return inspect_table(table_name)


# FUNCTION 2: GET TABLE DATA
def get_data(table_name):

    return get_table_data(table_name)


# FUNCTION 3: RUN A QUERY ON A TABLE
def run_query(table_name, columns="*", condition=None, params=None):

    return query_table(
        table_name,
        columns=columns,
        condition=condition,
        params=params
    )


# FUNCTION 4: LIST ALL DATABASE TABLES
def list_tables():

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("SHOW TABLES")
            )

            tables = [row[0] for row in result]

            return tables

    except Exception as error:

        print("Error while listing tables!")
        print(error)

        return None


# FUNCTION 5: GET ALL DATABASE SCHEMAS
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


# FUNCTION 6: CONVERT DATABASE SCHEMAS INTO TEXT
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


# FUNCTION 7: DELETE A DATABASE TABLE
def delete_table(table_name):

    import re

    try:

        # STEP 1: Get the existing database tables.
        available_tables = list_tables()

        if available_tables is None:
            return False, "Could not retrieve database tables!"

        # STEP 2: Check whether the selected table exists.
        if table_name not in available_tables:
            return False, "Selected dataset does not exist!"

        # STEP 3: Validate the table name.
        if not re.fullmatch(r"[A-Za-z0-9_]+", table_name):
            return False, "Invalid table name!"

        # STEP 4: Delete the selected table.
        with engine.begin() as connection:

            connection.execute(
                text(f"DROP TABLE `{table_name}`")
            )

        return True, f"Dataset '{table_name}' deleted successfully!"

    except Exception as error:

        return False, f"Error deleting dataset: {error}"
