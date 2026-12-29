
import pandas as pd
from sqlalchemy import text

from app.database.readonly_connection import readonly_engine
from app.agent.sql_validator import validate_sql


# Maximum number of rows returned to the application
MAX_ROWS = 1000


# FUNCTION 1: EXECUTE A VALIDATED SQL QUERY
def execute_readonly_query(sql_query, allowed_schemas):

    # STEP 1: Validate SQL before execution
    is_valid, message = validate_sql(
        sql_query,
        allowed_schemas=allowed_schemas
    )

    if not is_valid:
        print("\nSQL query rejected!")
        print("Reason:", message)
        return None

    print("\nSQL validation successful!")

    try:

        # STEP 2: Connect using the read-only database account
        with readonly_engine.connect() as connection:

            # STEP 3: Execute the validated SQL query
            result = connection.execute(
                text(sql_query)
            )

            # STEP 4: Fetch a maximum of 1000 rows
            rows = result.fetchmany(MAX_ROWS)

            # STEP 5: Get column names
            columns = result.keys()

            # STEP 6: Convert results into a Pandas DataFrame
            df = pd.DataFrame(
                rows,
                columns=columns
            )

            # STEP 7: Display execution information
            print("\nQuery executed successfully!")
            print("Rows returned:", len(df))

            # STEP 8: Handle empty query results
            if df.empty:
                print("No matching records found!")

            # STEP 9: Return the DataFrame
            return df

    except Exception as error:

        # STEP 10: Handle database execution errors
        print("\nError while executing SQL query!")
        print("Error:", error)

        return None


# FUNCTION 2: TEST THE SQL EXECUTOR
if __name__ == "__main__":

    # Import function to retrieve database schemas
    from app.database.db_tools import get_all_schemas

    # STEP 1: Retrieve database schemas
    print("\nRetrieving database schemas...")

    allowed_schemas = get_all_schemas()

    if not allowed_schemas:

        print("Error: Could not retrieve database schemas!")

    else:

        # STEP 2: Define a sample SQL query
        query = """
        SELECT Name, Salary
        FROM employees
        WHERE Salary > 50000
        """

        print("\nSQL Query:")
        print(query)

        # STEP 3: Execute the SQL query
        result = execute_readonly_query(
            query,
            allowed_schemas
        )

        # STEP 4: Display query results
        if result is not None:

            print("\nQuery Results:")
            print(result.to_string(index=False))
