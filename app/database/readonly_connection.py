
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# STEP 1: Find the project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# STEP 2: Load environment variables from .env
load_dotenv(BASE_DIR / ".env")


# STEP 3: Read database configuration
DB_HOST = os.getenv("DB_HOST")
DB_PORT = int(os.getenv("DB_PORT", "3306"))

DB_USER = os.getenv("READONLY_DB_USER")
DB_PASSWORD = os.getenv("READONLY_DB_PASSWORD")
DB_NAME = os.getenv("READONLY_DB_NAME")


# STEP 4: Check whether configuration is available
if not all([DB_HOST, DB_USER, DB_PASSWORD, DB_NAME]):
    raise ValueError(
        "Missing read-only database configuration in .env!"
    )


# STEP 5: Build the database URL
DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME
)


# STEP 6: Create a separate SQLAlchemy engine
readonly_engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)


# STEP 7: Test the read-only connection
def test_readonly_connection():

    try:

        with readonly_engine.connect() as connection:

            result = connection.execute(
                text("SELECT VERSION()")
            )

            version = result.scalar()

            print("Read-only database connected successfully!")
            print("MySQL Version:", version)

    except Exception as error:

        print("Read-only database connection failed!")
        print("Error:", error)


# STEP 8: Run the test when this file is executed directly
if __name__ == "__main__":
    test_readonly_connection()
