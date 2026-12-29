
import sqlglot
from sqlglot import exp


# ==========================================
# FUNCTIONS ALLOWED IN SQL QUERIES
# ==========================================

ALLOWED_FUNCTIONS = {
    "COUNT",
    "SUM",
    "AVG",
    "MIN",
    "MAX",
    "ROUND",
    "ABS",
    "UPPER",
    "LOWER",
    "CONCAT",
    "COALESCE",
    "IFNULL",
    "YEAR",
    "MONTH",
    "DAY"
}


# ==========================================
# FUNCTION 1: VALIDATE SQL QUERY
# ==========================================

def validate_sql(sql_query, allowed_schemas=None):

    # STEP 1: Check whether SQL query is empty
    if not sql_query or not sql_query.strip():

        return False, "SQL query is empty!"

    try:

        # STEP 2: Parse SQL using MySQL syntax
        parsed_queries = sqlglot.parse(
            sql_query,
            read="mysql",
            error_level=sqlglot.ErrorLevel.RAISE
        )

        # Remove empty statements
        parsed_queries = [
            query for query in parsed_queries
            if query is not None
        ]

        # STEP 3: Reject multiple SQL statements
        if len(parsed_queries) != 1:

            return False, "Only one SQL statement is allowed!"

        parsed_query = parsed_queries[0]

        # STEP 4: Allow only SELECT queries
        if not isinstance(parsed_query, exp.Select):

            return False, "Only SELECT queries are allowed!"

        # STEP 5: Reject nested queries, CTEs and UNION
        if parsed_query.find(exp.Subquery):

            return False, "Nested queries are not allowed!"

        if parsed_query.find(exp.CTE):

            return False, "CTE queries are not allowed!"

        if parsed_query.find(exp.Union):

            return False, "UNION queries are not allowed!"

        # STEP 6: Reject JOIN operations for now
        if parsed_query.args.get("joins"):

            return False, "JOIN queries are not supported yet!"

        # STEP 7: Reject SELECT INTO
        if parsed_query.find(exp.Into):

            return False, "SELECT INTO is not allowed!"

        # STEP 8: Reject locking queries
        if parsed_query.args.get("locks"):

            return False, "Locking queries are not allowed!"

        # ======================================
        # STEP 9: VALIDATE SQL FUNCTIONS
        # ======================================

        for function in parsed_query.find_all(exp.Func):

            # AND, OR and NOT are logical operators,
            # not SQL functions. Allow them.
            if isinstance(
                function,
                (exp.And, exp.Or, exp.Not)
            ):
                continue

            function_name = str(
                getattr(function, "name", "")
            ).upper()

            sql_function_name = str(
                function.sql_name()
            ).upper()

            # Identify actual function name
            if sql_function_name == "ANONYMOUS":

                actual_function = function_name

            else:

                actual_function = sql_function_name

            # Reject unsupported functions
            if actual_function not in ALLOWED_FUNCTIONS:

                return False, (
                    f"Unsupported or unsafe function: "
                    f"{actual_function}"
                )

        # ======================================
        # STEP 10: VALIDATE DATABASE SCHEMA
        # ======================================

        if allowed_schemas is not None:

            # Convert schema names to lowercase
            schemas = {
                table.lower(): {
                    column.lower()
                    for column in columns.keys()
                }
                for table, columns in allowed_schemas.items()
            }

            # STEP 11: Find all tables
            tables = list(
                parsed_query.find_all(exp.Table)
            )

            if not tables:

                return False, (
                    "Query must reference a database table!"
                )

            # Support one table at a time
            if len(tables) != 1:

                return False, (
                    "Only one table is supported currently!"
                )

            table = tables[0]

            table_name = table.name.lower()

            # Reject qualified table names
            if table.db or table.catalog:

                return False, (
                    "Qualified table names are not allowed!"
                )

            # Check whether table exists
            if table_name not in schemas:

                return False, f"Unknown table: {table.name}"

            # STEP 12: Create table alias mapping
            table_aliases = {
                table.alias_or_name.lower(): table_name
            }

            # STEP 13: Collect SELECT aliases
            select_aliases = {
                alias.alias.lower()
                for alias in parsed_query.expressions
                if isinstance(alias, exp.Alias)
            }

            # STEP 14: Validate every column
            for column in parsed_query.find_all(exp.Column):

                column_name = column.name.lower()

                # Check qualified columns
                if column.table:

                    table_alias = column.table.lower()

                    if table_alias not in table_aliases:

                        return False, (
                            f"Unknown table or alias: "
                            f"{column.table}"
                        )

                    actual_table = table_aliases[table_alias]

                    # Allow SELECT *
                    if column_name == "*":
                        continue

                    if column_name not in schemas[actual_table]:

                        return False, (
                            f"Unknown column: {column.name}"
                        )

                else:

                    # Allow SELECT aliases in GROUP BY or ORDER BY
                    if column_name in select_aliases:

                        if (
                            column.find_ancestor(exp.Order)
                            or column.find_ancestor(exp.Group)
                        ):
                            continue

                    # Allow SELECT *
                    if column_name == "*":
                        continue

                    # Validate against selected table
                    if column_name not in schemas[table_name]:

                        return False, (
                            f"Unknown column: {column.name}"
                        )

        # STEP 15: Query passed validation
        return True, (
            "SQL query passed security validation!"
        )

    except sqlglot.errors.ParseError as error:

        return False, f"Invalid SQL syntax: {error}"

    except Exception as error:

        return False, f"SQL validation error: {error}"
