
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ==========================================
# STEP 1: PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


# ==========================================
# STEP 2: CONFIGURATION HELPER
# ==========================================

def get_config(key, default=None):

    value = os.getenv(key)

    if value is not None:
        return value

    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


DATABASE_ENV = str(
    get_config("DATABASE_ENV", "local")
).lower()


# ==========================================
# STEP 3: DATABASE CONFIGURATION
# ==========================================

if DATABASE_ENV == "cloud":

    DB_HOST = get_config("TIDB_HOST")
    DB_PORT = int(get_config("TIDB_PORT", "4000"))

    DB_USER = get_config("TIDB_READONLY_USER")
    DB_PASSWORD = get_config("TIDB_READONLY_PASSWORD")
    DB_NAME = get_config("TIDB_DATABASE", "querypilot_ai")

    CA_FILE = get_config("TIDB_CA_PATH", "tidb_ca.pem")
    CA_PATH = BASE_DIR / CA_FILE

    if not all([DB_HOST, DB_USER, DB_PASSWORD, DB_NAME]):
        raise ValueError(
            "Missing TiDB read-only configuration!"
        )

    if not CA_PATH.exists():
        raise FileNotFoundError(
            "TiDB CA certificate not found!"
        )

    CONNECT_ARGS = {
        "ssl": {
            "ca": str(CA_PATH)
        }
    }

elif DATABASE_ENV == "local":

    DB_HOST = get_config("DB_HOST")
    DB_PORT = int(get_config("DB_PORT", "3306"))

    DB_USER = get_config("READONLY_DB_USER")
    DB_PASSWORD = get_config("READONLY_DB_PASSWORD")
    DB_NAME = get_config("READONLY_DB_NAME")

    if not all([DB_HOST, DB_USER, DB_PASSWORD, DB_NAME]):
        raise ValueError(
            "Missing local read-only database configuration!"
        )

    CONNECT_ARGS = {}

else:

    raise ValueError(
        "Invalid DATABASE_ENV. Choose 'local' or 'cloud'."
    )


# ==========================================
# STEP 4: BUILD DATABASE URL
# ==========================================

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME
)


# ==========================================
# STEP 5: CREATE READ-ONLY ENGINE
# ==========================================

readonly_engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args=CONNECT_ARGS
)


# ==========================================
# STEP 6: TEST READ-ONLY CONNECTION
# ==========================================

def test_readonly_connection():

    try:

        with readonly_engine.connect() as connection:

            result = connection.execute(
                text("SELECT VERSION()")
            )

            version = result.scalar()

            print("Read-only database connected successfully!")
            print("Database environment:", DATABASE_ENV)
            print("Database version:", version)

    except Exception as error:

        print("Read-only database connection failed!")
        print("Error:", error)


if __name__ == "__main__":

    test_readonly_connection()
