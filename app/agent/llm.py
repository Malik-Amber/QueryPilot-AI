
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# ==========================================
# STEP 1: FIND PROJECT ROOT DIRECTORY
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]


# ==========================================
# STEP 2: LOAD LOCAL ENVIRONMENT VARIABLES
# ==========================================

load_dotenv(BASE_DIR / ".env")


# ==========================================
# STEP 3: RETRIEVE GEMINI API KEY
# ==========================================

API_KEY = os.getenv("GEMINI_API_KEY")

# If not available in environment variables,
# try retrieving it from Streamlit Secrets.

if not API_KEY:

    try:

        import streamlit as st

        API_KEY = st.secrets.get("GEMINI_API_KEY")

    except Exception:

        API_KEY = None


if not API_KEY:

    raise ValueError(
        "Gemini API key not found. "
        "Configure GEMINI_API_KEY in .env "
        "or Streamlit Secrets."
    )


# ==========================================
# STEP 4: CREATE GEMINI CLIENT
# ==========================================

client = genai.Client(
    api_key=API_KEY
)


# ==========================================
# STEP 5: DEFINE GEMINI MODEL
# ==========================================

MODEL_NAME = "gemini-3.5-flash-lite"


# ==========================================
# RETRY CONFIGURATION
# ==========================================

MAX_RETRIES = 3

RETRY_DELAY = 2

RETRYABLE_ERRORS = [
    "503",
    "UNAVAILABLE",
    "429",
    "RESOURCE_EXHAUSTED",
    "500",
    "INTERNAL",
    "502",
    "504"
]


# ==========================================
# FUNCTION 1: SEND PROMPT TO GEMINI
# ==========================================

def ask_gemini(prompt):

    # STEP 1: Check whether prompt is empty
    if not prompt or not prompt.strip():

        print("Error: Prompt cannot be empty!")

        return None

    # STEP 2: Attempt Gemini API request
    for attempt in range(1, MAX_RETRIES + 1):

        try:

            print(
                f"\nSending request to Gemini... "
                f"(Attempt {attempt}/{MAX_RETRIES})"
            )

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            # STEP 3: Check response
            if not response or not response.text:

                print(
                    "Gemini returned an empty response!"
                )

                return None

            # STEP 4: Return generated response
            print("Gemini response received successfully!")

            return response.text.strip()

        except Exception as error:

            error_message = str(error).upper()

            print("\nGemini API Error!")
            print("Error:", error)

            # STEP 5: Check whether error is temporary
            is_retryable = any(
                error_code in error_message
                for error_code in RETRYABLE_ERRORS
            )

            if not is_retryable:

                print(
                    "This error is not temporary. "
                    "Retry cancelled."
                )

                return None

            # STEP 6: Stop after maximum retries
            if attempt == MAX_RETRIES:

                print(
                    "\nGemini is still unavailable "
                    "after maximum retry attempts."
                )

                return None

            # STEP 7: Exponential backoff
            delay = RETRY_DELAY * (2 ** (attempt - 1))

            print(
                f"Retrying Gemini request in {delay} seconds..."
            )

            time.sleep(delay)

    return None
