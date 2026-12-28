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

    # Create the conversations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create the chat_messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
                ON DELETE CASCADE
        )
    """)

    connection.commit()
    connection.close()


def save_study_plan(exam_name, exam_date, study_hours, tasks):
    # Open a database connection
    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Insert the study plan
        cursor.execute("""
            INSERT INTO study_plans
            (exam_name, exam_date, study_hours)
            VALUES (?, ?, ?)
        """, (exam_name, exam_date, study_hours))

        # Get the ID automatically assigned to the new plan
        plan_id = cursor.lastrowid

        # Insert each task belonging to this plan
        for task in tasks:
            cursor.execute("""
                INSERT INTO study_tasks
                (plan_id, title, date, completed, hours)
                VALUES (?, ?, ?, ?, ?)
            """, (
                plan_id,
                task["title"],
                task["date"],
                int(task["completed"]),
                task["hours"]
            ))

        # Save all changes
        connection.commit()

        return plan_id

    except Exception:
        # Undo changes if something goes wrong
        connection.rollback()
        raise

    finally:
        # Always close the connection
        connection.close()


def add_study_task(plan_id, title, date, hours):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO study_tasks (plan_id, title, date, completed, hours)
        VALUES (?, ?, ?, ?, ?)
    """, (plan_id, title, date, 0, hours))

    connection.commit()

    task_id = cursor.lastrowid

    connection.close()

    return task_id


def delete_study_task(task_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM study_tasks
        WHERE id = ?
    """, (task_id,))

    connection.commit()

    deleted = cursor.rowcount > 0

    connection.close()

    return deleted

def get_all_study_plans():
    # Open a database connection
    connection = get_connection()
    cursor = connection.cursor()

    # Retrieve all study plans
    cursor.execute("SELECT * FROM study_plans")

    plans = cursor.fetchall()

    # Store the plans and their tasks
    result = []

    for plan in plans:

        # Retrieve tasks belonging to this plan
        cursor.execute("""
            SELECT * FROM study_tasks
            WHERE plan_id = ?
        """, (plan["id"],))

        tasks = cursor.fetchall()

        # Convert the plan and its tasks into dictionaries
        plan_data = dict(plan)
        plan_data["tasks"] = [dict(task) for task in tasks]

        result.append(plan_data)

    connection.close()

    return result

def update_task_completion(task_id, completed):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE study_tasks
            SET completed = ?
            WHERE id = ?
        """, (int(completed), task_id))

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_task_title(task_id, new_title):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE study_tasks
        SET title = ?
        WHERE id = ?
    """, (new_title, task_id))

    connection.commit()

    updated = cursor.rowcount > 0

    connection.close()

    return updated


def update_study_task_schedule(task_id, date, hours):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE study_tasks
            SET date = ?, hours = ?
            WHERE id = ?
        """, (date, hours, task_id))

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def rename_study_plan(plan_id, exam_name):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE study_plans
            SET exam_name = ?
            WHERE id = ?
        """, (exam_name, plan_id))

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_study_plan(plan_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            DELETE FROM study_plans
            WHERE id = ?
        """, (plan_id,))

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def create_conversation(title="New conversation"):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO conversations (title)
        VALUES (?)
    """, (title,))

    conversation_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return conversation_id


def save_chat_message(conversation_id, role, content):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO chat_messages (conversation_id, role, content)
        VALUES (?, ?, ?)
    """, (conversation_id, role, content))

    cursor.execute("""
        UPDATE conversations
        SET updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (conversation_id,))

    connection.commit()
    connection.close()


def get_conversation_messages(conversation_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT role, content, created_at
        FROM chat_messages
        WHERE conversation_id = ?
        ORDER BY id ASC
    """, (conversation_id,))

    messages = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return messages


def get_all_conversations():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, title, created_at, updated_at
        FROM conversations
        ORDER BY updated_at DESC
    """)

    conversations = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return conversations

if __name__ == "__main__":
    create_tables()

    # Create a temporary test plan
    test_tasks = [
        {
            "title": "Test task 1",
            "date": "2027-01-10",
            "completed": False,
            "hours": 2
        },
        {
            "title": "Test task 2",
            "date": "2027-01-11",
            "completed": False,
            "hours": 2
        }
    ]

    test_plan_id = save_study_plan(
        "DELETE TEST",
        "2027-01-15",
        2,
        test_tasks
    )

    print("Created test plan:", test_plan_id)

    # Delete the test plan
    deleted = delete_study_plan(test_plan_id)

    print("Successfully deleted:", deleted)

    # Check whether the plan still exists
    plans = get_all_study_plans()

    remaining_test_plans = [
        plan for plan in plans
        if plan["id"] == test_plan_id
    ]

    print("Remaining test plans:", len(remaining_test_plans))