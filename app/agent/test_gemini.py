
# Import Gemini API function.
from app.agent.llm import ask_gemini

# Import SQL generation and cleaning functions.
from app.agent.sql_generator import (
    create_sql_prompt,
    clean_sql_response
)

# Import database schema functions.
from app.database.db_tools import (
    get_schema_text,
    get_all_schemas
)

# Import read-only query executor.
from app.database.query_executor import execute_readonly_query


# ==========================================
# FUNCTION 1: PROCESS USER QUESTION
# ==========================================

def process_question(question):

    # STEP 1: Validate user input.
    if not question or not question.strip():

        return {
            "success": False,
            "error": "Please enter a question!"
        }

    # STEP 2: Retrieve database schema.
    schema_text = get_schema_text()

    allowed_schemas = get_all_schemas()

    if not schema_text or not allowed_schemas:

        return {
            "success": False,
            "error": "Could not retrieve database information!"
        }

    # STEP 3: Create prompt for Gemini.
    prompt = create_sql_prompt(
        question,
        schema_text
    )

    # STEP 4: Generate SQL using Gemini.
    response = ask_gemini(prompt)

    if not response:

        return {
            "success": False,
            "error": "Could not get a response from Gemini!"
        }

    # STEP 5: Clean Gemini response.
    sql_query = clean_sql_response(response)

    if not sql_query:

        return {
            "success": False,
            "error": "SQL generation failed!"
        }

    # STEP 6: Check whether the question is database-related.
    if sql_query == "NOT_DATABASE_QUESTION":

        return {
            "success": False,
            "error": (
                "Sorry, I can only answer questions "
                "that can be answered using your database."
            )
        }

    # STEP 7: Execute validated SQL query.
    result = execute_readonly_query(
        sql_query,
        allowed_schemas
    )

    if result is None:

        return {
            "success": False,
            "error": "Could not retrieve query results!",
            "sql": sql_query
        }

    # STEP 8: Return SQL and results.
    return {
        "success": True,
        "sql": sql_query,
        "result": result
    }


# ==========================================
# FUNCTION 2: RUN QUERYPILOT THROUGH TERMINAL
# ==========================================

def run_querypilot():

    print("\nWelcome to QueryPilot AI!")

    question = input(
        "\nAsk your database a question: "
    )

    print("\nProcessing your question...")

    response = process_question(question)

    if not response["success"]:

        print("\nError:")

        print(response["error"])

        if response.get("sql"):

            print("\nGenerated SQL:")

            print(response["sql"])

        return

    print("\nGenerated SQL Query:")

    print(response["sql"])

    print("\nQuery Results:")

    print(
        response["result"].to_string(index=False)
    )


# ==========================================
# MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    run_querypilot()
