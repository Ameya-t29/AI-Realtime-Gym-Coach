import sqlite3
import streamlit as st
from pathlib import Path

_DB_PATH = str(Path(__file__).parent.parent.parent / "data.db")


@st.cache_resource  #
def _get_connection():
    conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # returns row with their names[id, age, name] and not with number [0, 1, 2]
    return conn


def init_db():
    conn = _get_connection()

    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS exercises(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                exercise_name TEXT NOT NULL,
                reps INTEGER NOT NULL DEFAULT 0,
                sets INTEGER NOT NULL DEFAULT 0,
                time INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Check whether created_at already exists
        columns = conn.execute(
            "PRAGMA table_info(exercises)"
        ).fetchall()

        column_names = [column["name"] for column in columns]

        if "created_at" not in column_names:
            conn.execute("""
                ALTER TABLE exercises
                ADD COLUMN created_at TIMESTAMP
            """)

            # Assign a timestamp to existing records
            conn.execute("""
                UPDATE exercises
                SET created_at = CURRENT_TIMESTAMP
                WHERE created_at IS NULL
            """)


def get_user(username):  # finds the username from create_user
    conn = _get_connection()

    return conn.execute("""
        SELECT * FROM users WHERE username = ?
    """, (username,)).fetchone()  # fetchone => username is unique


def create_user(username):  # creates new user and calls get_user to return the user
    conn = _get_connection()

    with conn:
        conn.execute("""
            INSERT INTO users (username) VALUES (?)
        """, (username,))

    return get_user(username)


def get_or_create_user(username):  # returns user (calling get_user), if not creates a new user (calling create_user)
    user = get_user(username)

    if user is None:
        user = create_user(username)

    return user


def add_exercise(user_id, exercise_name, reps, sets, time):
    conn = _get_connection()

    with conn:
        existing = conn.execute("""
            SELECT * FROM exercises
            WHERE user_id = ? AND exercise_name = ? AND DATE(created_at) = DATE('now')
        """, (user_id, exercise_name)).fetchone()

        if existing:  # if exercise existing with same exercise-name, date and id => update reps, sets and time
            conn.execute("""
                UPDATE exercises
                SET reps = reps + ?, sets = sets + ?, time = time + ?
                WHERE id = ?
            """, (reps, sets, time, existing['id']))

        else:
            conn.execute("""
                INSERT INTO exercises
                (user_id, exercise_name, sets, reps, time, created_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (user_id, exercise_name, sets, reps, time))


def get_users_exercise(user_id):  # returns all the exercise the user has done (workout history)
    conn = _get_connection()

    return conn.execute("""
        SELECT * FROM exercises
        WHERE user_id = ?
    """, (user_id,)).fetchall()