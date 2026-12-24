
import sqlite3
from pathlib import Path

# Find the main Examly project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Set the location of our database file
DATABASE_PATH = BASE_DIR / "examly.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    # Return database rows as dictionaries-like objects
    connection.row_factory = sqlite3.Row

    return connection

def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    # Create the study_plans table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_name TEXT NOT NULL,
            exam_date TEXT NOT NULL,
            study_hours INTEGER NOT NULL
        )
    """)

    # Create the study_tasks table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            date TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            hours INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES study_plans(id)
                ON DELETE CASCADE
        )
    """)

    connection.commit()
    connection.close()

if __name__ == "__main__":
    create_tables()

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table';
    """)

    tables = cursor.fetchall()

    print("Tables in Examly database:")

    for table in tables:
        print(table["name"])

    connection.close()