
# ==========================================
# LOCALSTAY - DATABASE CONFIGURATION
# ==========================================

# STEP 1: Import required libraries

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# STEP 2: Locate the project directory

PROJECT_ROOT = Path(__file__).resolve().parent.parent


# STEP 3: Create the database directory

DATABASE_DIR = PROJECT_ROOT / "data"

DATABASE_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# STEP 4: Define the database file location

DATABASE_PATH = DATABASE_DIR / "localstay.db"


# STEP 5: Create the database connection URL

DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"


# STEP 6: Create the SQLAlchemy engine

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)


# STEP 7: Create the base class for database models

class Base(DeclarativeBase):
    pass


# STEP 8: Create a database session factory

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# STEP 9: Test the database connection

if __name__ == "__main__":

    with engine.connect() as connection:

        result = connection.exec_driver_sql("SELECT 1")

        print(
            "Database connection successful:",
            result.scalar_one()
        )

    print("\nDatabase file location:")
    print(DATABASE_PATH)
