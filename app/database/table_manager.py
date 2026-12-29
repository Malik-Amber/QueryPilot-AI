
import re

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import engine


# ==========================================
# FUNCTION 1: CREATE CUSTOMERS TABLE
# ==========================================

def create_customers_table():

    query = text("""
        CREATE TABLE IF NOT EXISTS customers_python (
            customer_id INT PRIMARY KEY,
            name VARCHAR(100),
            age INT,
            city VARCHAR(100)
        )
    """)

    with engine.begin() as connection:

        connection.execute(query)

    print("Table created successfully!")


# ==========================================
# FUNCTION 2: LIST AVAILABLE TABLES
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

        print("Error retrieving tables:", error)

        return []


# ==========================================
# FUNCTION 3: DELETE DATABASE TABLE
# ==========================================

def delete_table(table_name):

    # Validate table name
    if not isinstance(table_name, str) or not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]{0,63}",
        table_name
    ):

        print("Error: Invalid table name!")

        return False

    try:

        # Check whether table exists
        tables = list_tables()

        if table_name not in tables:

            print(
                f"Table '{table_name}' does not exist."
            )

            return False

        # Delete table
        query = text(
            f"DROP TABLE `{table_name}`"
        )

        with engine.begin() as connection:

            connection.execute(query)

        print(
            f"Table '{table_name}' deleted successfully!"
        )

        return True

    except SQLAlchemyError as error:

        print(
            "Error deleting table:",
            error
        )

        return False


# ==========================================
# MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    create_customers_table()

    print("\nAvailable database tables:")

    print(list_tables())
