
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


# ==========================================
# CONFIGURATION HELPER
# ==========================================

def get_config(key, default=None):

    # First check environment variables (.env locally)
    value = os.getenv(key)

    if value is not None:
        return value

    # Then check Streamlit Secrets (cloud deployment)
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


# ==========================================
# DATABASE ENVIRONMENT
# ==========================================

DATABASE_ENV = str(
    get_config("DATABASE_ENV", "local")
).lower()


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

if DATABASE_ENV == "cloud":

    DB_HOST = get_config("TIDB_HOST")
    DB_PORT = int(get_config("TIDB_PORT", "4000"))
    DB_USER = get_config("TIDB_USER")
    DB_PASSWORD = get_config("TIDB_PASSWORD")
    DB_NAME = get_config("TIDB_DATABASE", "querypilot_ai")

    CA_FILE = get_config("TIDB_CA_PATH", "tidb_ca.pem")
    CA_PATH = BASE_DIR / CA_FILE

    if not all([DB_HOST, DB_USER, DB_PASSWORD, DB_NAME]):
        raise ValueError("Missing TiDB Cloud configuration!")

    if not CA_PATH.exists():
        raise FileNotFoundError("TiDB CA certificate not found!")

    CONNECT_ARGS = {
        "ssl": {
            "ca": str(CA_PATH)
        }
    }

elif DATABASE_ENV == "local":

    DB_HOST = get_config("DB_HOST")
    DB_PORT = int(get_config("DB_PORT", "3306"))
    DB_USER = get_config("DB_USER")
    DB_PASSWORD = get_config("DB_PASSWORD")
    DB_NAME = get_config("DB_NAME")

    if not all([DB_HOST, DB_USER, DB_PASSWORD, DB_NAME]):
        raise ValueError("Missing local MySQL configuration!")

    CONNECT_ARGS = {}

else:

    raise ValueError(
        "Invalid DATABASE_ENV. Choose 'local' or 'cloud'."
    )


# ==========================================
# CREATE DATABASE CONNECTION
# ==========================================

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args=CONNECT_ARGS
)


# ==========================================
# TEST DATABASE CONNECTION
# ==========================================

def test_connection():

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT VERSION()")
            )

            version = result.scalar()

            print("Database connected successfully!")
            print("Database environment:", DATABASE_ENV)
            print("Database version:", version)

    except Exception as error:

        print("Database connection failed!")
        print("Error:", error)


if __name__ == "__main__":

    test_connection()
