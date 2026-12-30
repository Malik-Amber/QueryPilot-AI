
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    select,
    func,
    inspect
)
from sqlalchemy.engine import URL


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def get_config(key, default=None):
    return os.getenv(key, default)


# ==========================================
# LOCAL MYSQL CONNECTION
# ==========================================

def create_local_engine():

    url = URL.create(
        drivername="mysql+pymysql",
        username=get_config("DB_USER"),
        password=get_config("DB_PASSWORD"),
        host=get_config("DB_HOST"),
        port=int(get_config("DB_PORT", "3306")),
        database=get_config("DB_NAME")
    )

    return create_engine(url, pool_pre_ping=True)


# ==========================================
# TIDB CLOUD CONNECTION
# ==========================================

def create_tidb_engine():

    ca_path = BASE_DIR / get_config(
        "TIDB_CA_PATH",
        "tidb_ca.pem"
    )

    if not ca_path.exists():
        raise FileNotFoundError(
            f"TiDB CA certificate not found: {ca_path}"
        )

    url = URL.create(
        drivername="mysql+pymysql",
        username=get_config("TIDB_USER"),
        password=get_config("TIDB_PASSWORD"),
        host=get_config("TIDB_HOST"),
        port=int(get_config("TIDB_PORT", "4000")),
        database=get_config("TIDB_DATABASE", "querypilot_ai")
    )

    return create_engine(
        url,
        connect_args={
            "ssl": {
                "ca": str(ca_path)
            }
        },
        pool_pre_ping=True
    )


# ==========================================
# TABLE MIGRATION
# ==========================================

def migrate_tables(source_engine, target_engine):

    source_inspector = inspect(source_engine)
    target_inspector = inspect(target_engine)

    source_tables = source_inspector.get_table_names()
    target_tables = target_inspector.get_table_names()

    if not source_tables:
        print("No local tables available for migration.")
        return False

    # Safety check: do not overwrite existing tables.
    existing_tables = set(source_tables).intersection(
        set(target_tables)
    )

    if existing_tables:
        print("\nMigration stopped!")
        print("These tables already exist in TiDB Cloud:")

        for table_name in existing_tables:
            print(f" - {table_name}")

        print("\nNo tables were migrated.")
        return False

    # Reflect local table structures.
    source_metadata = MetaData()
    source_metadata.reflect(
        bind=source_engine,
        only=source_tables
    )

    print("\n========== STARTING MIGRATION ==========")

    migrated_tables = []

    for table_name in source_tables:

        print(f"\nMigrating table: {table_name}")

        source_table = source_metadata.tables[table_name]

        # Create the table structure in TiDB Cloud.
        target_table = source_table.to_metadata(MetaData())

        target_table.create(
            bind=target_engine,
            checkfirst=False
        )

        print("Table structure created.")

        # Copy records in batches.
        total_copied = 0
        batch_size = 1000

        with source_engine.connect() as source_connection:

            with target_engine.begin() as target_connection:

                while True:

                    statement = (
                        select(source_table)
                        .offset(total_copied)
                        .limit(batch_size)
                    )

                    rows = source_connection.execute(
                        statement
                    ).mappings().all()

                    if not rows:
                        break

                    target_connection.execute(
                        target_table.insert(),
                        [dict(row) for row in rows]
                    )

                    total_copied += len(rows)

        print(f"Records copied: {total_copied}")

        migrated_tables.append(table_name)

    print("\n========== MIGRATION COMPLETED ==========")

    return True


# ==========================================
# VERIFY MIGRATED DATA
# ==========================================

def verify_migration(source_engine, target_engine):

    source_inspector = inspect(source_engine)
    target_inspector = inspect(target_engine)

    source_tables = source_inspector.get_table_names()

    print("\n========== MIGRATION VERIFICATION ==========")

    all_verified = True

    for table_name in source_tables:

        source_table = Table(
            table_name,
            MetaData(),
            autoload_with=source_engine
        )

        target_table = Table(
            table_name,
            MetaData(),
            autoload_with=target_engine
        )

        with source_engine.connect() as connection:

            source_count = connection.execute(
                select(func.count()).select_from(source_table)
            ).scalar_one()

        with target_engine.connect() as connection:

            target_count = connection.execute(
                select(func.count()).select_from(target_table)
            ).scalar_one()

        status = "PASS" if source_count == target_count else "FAIL"

        if source_count != target_count:
            all_verified = False

        print(f"\nTable: {table_name}")
        print(f"Local MySQL rows: {source_count}")
        print(f"TiDB Cloud rows: {target_count}")
        print(f"Verification: {status}")

    print("\n============================================")

    if all_verified:
        print("All tables verified successfully!")
    else:
        print("Some tables failed verification.")

    return all_verified


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    local_engine = None
    tidb_engine = None

    try:

        print("Connecting to both databases...")

        local_engine = create_local_engine()
        tidb_engine = create_tidb_engine()

        print("Both databases connected successfully.")

        migration_success = migrate_tables(
            local_engine,
            tidb_engine
        )

        if migration_success:

            verify_migration(
                local_engine,
                tidb_engine
            )

    except Exception as error:

        print("\nMigration failed.")
        print(f"Error: {error}")

    finally:

        if local_engine:
            local_engine.dispose()

        if tidb_engine:
            tidb_engine.dispose()
