
import pandas as pd
from sqlalchemy import text

from app.database.readonly_connection import readonly_engine
from app.agent.sql_validator import validate_sql


# ==========================================
# QUERY EXECUTION LIMITS
# ==========================================

MAX_ROWS = 1000


# ==========================================
# FUNCTION 1: EXECUTE VALIDATED SQL QUERY
# ==========================================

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

        # STEP 2: Connect using read-only database account
        with readonly_engine.connect() as connection:

            # STEP 3: Execute validated SQL query
            result = connection.execute(
                text(sql_query)
            )

            # STEP 4: Fetch maximum 1000 rows
            rows = result.fetchmany(MAX_ROWS)

            # STEP 5: Get column names
            columns = result.keys()

            # STEP 6: Convert results into DataFrame
            df = pd.DataFrame(
                rows,
                columns=columns
            )

            # STEP 7: Close result
            result.close()

            # STEP 8: Display execution information
            print("\nQuery executed successfully!")
            print("Rows returned:", len(df))

            if df.empty:
                print("No matching records found!")

            return df

    except Exception as error:

        print("\nError while executing SQL query!")
        print("Error:", error)

        return None


# ==========================================
# FUNCTION 2: TEST SQL EXECUTOR
# ==========================================

if __name__ == "__main__":

    from app.database.db_tools import get_all_schemas

    print("\nRetrieving database schemas...")

    allowed_schemas = get_all_schemas()

    if not allowed_schemas:

        print("Error: Could not retrieve database schemas!")

    else:

        query = """
        SELECT Name, Salary
        FROM employees
        WHERE Salary > 50000
        """

        print("\nSQL Query:")
        print(query)

        result = execute_readonly_query(
            query,
            allowed_schemas
        )

        if result is not None:

            print("\nQuery Results:")
            print(result.to_string(index=False))
