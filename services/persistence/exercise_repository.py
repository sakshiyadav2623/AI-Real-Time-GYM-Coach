
import sqlite3
import streamlit as st
from pathlib import Path


_DB_PATH = str(Path(__file__).parent.parent.parent / "data.db")


@st.cache_resource
def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(
        _DB_PATH,
        check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = _get_connection()

    with conn:
        # Users table
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Exercises table
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS exercises (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                exercise_name TEXT NOT NULL,
                reps INTEGER NOT NULL DEFAULT 0,
                sets INTEGER NOT NULL DEFAULT 0,
                time INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Prediction history table
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS workout_predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                target_week_start TEXT NOT NULL,
                predicted_reps INTEGER NOT NULL,
                actual_reps INTEGER DEFAULT NULL,
                prediction_error INTEGER DEFAULT NULL,
                error_percentage REAL DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                evaluated_at TIMESTAMP DEFAULT NULL,

                UNIQUE(user_id, target_week_start)
            )
            """
        )


def get_user(username: str) -> sqlite3.Row:
    conn = _get_connection()

    return conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()


def create_user(username: str) -> sqlite3.Row:
    conn = _get_connection()

    with conn:
        conn.execute(
            "INSERT INTO users (username) VALUES (?)",
            (username,)
        )

    return get_user(username)


def get_or_create_user(username: str) -> sqlite3.Row:
    user = get_user(username)

    if user is None:
        user = create_user(username)

    return user


def add_exercise(user_id, exercise_name, reps, sets, time):
    conn = _get_connection()

    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("Invalid user ID")

    if not isinstance(exercise_name, str) or not exercise_name.strip():
        raise ValueError("Exercise name cannot be empty")

    if reps < 0 or sets < 0 or time < 0:
        raise ValueError("Workout values cannot be negative")

    with conn:
        conn.execute(
            """
            INSERT INTO exercises
            (user_id, exercise_name, reps, sets, time)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, exercise_name, reps, sets, time)
        )


def get_users_exercises(user_id):
    conn = _get_connection()

    return conn.execute(
        """
        SELECT * FROM exercises
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (user_id,)
    ).fetchall()


# Save or update a weekly prediction
def save_weekly_prediction(user_id, target_week_start, predicted_reps):

    conn = _get_connection()

    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("Invalid user ID")

    if predicted_reps < 0:
        raise ValueError("Predicted reps cannot be negative")

    with conn:
        conn.execute(
            """
            INSERT INTO workout_predictions
            (user_id, target_week_start, predicted_reps)
            VALUES (?, ?, ?)

            ON CONFLICT(user_id, target_week_start)
            DO UPDATE SET
                predicted_reps = excluded.predicted_reps
            WHERE workout_predictions.actual_reps IS NULL
            """,
            (user_id, str(target_week_start), int(predicted_reps))
        )


# Retrieve prediction history for a user
def get_user_predictions(user_id):

    conn = _get_connection()

    return conn.execute(
        """
        SELECT *
        FROM workout_predictions
        WHERE user_id = ?
        ORDER BY target_week_start DESC
        """,
        (user_id,)
    ).fetchall()


# Save actual weekly reps and evaluate prediction
def evaluate_weekly_prediction(user_id, target_week_start, actual_reps):

    conn = _get_connection()

    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("Invalid user ID")

    if actual_reps < 0:
        raise ValueError("Actual reps cannot be negative")

    prediction = conn.execute(
        """
        SELECT predicted_reps
        FROM workout_predictions
        WHERE user_id = ? AND target_week_start = ?
        """,
        (user_id, str(target_week_start))
    ).fetchone()

    if prediction is None:
        return False

    predicted_reps = int(prediction["predicted_reps"])
    actual_reps = int(actual_reps)

    error = abs(predicted_reps - actual_reps)

    if predicted_reps > 0:
        error_percentage = round(
            (error / predicted_reps) * 100, 2
        )
    else:
        error_percentage = 0.0 if actual_reps == 0 else None

    with conn:
        conn.execute(
            """
            UPDATE workout_predictions
            SET actual_reps = ?,
                prediction_error = ?,
                error_percentage = ?,
                evaluated_at = CURRENT_TIMESTAMP
            WHERE user_id = ? AND target_week_start = ?
            """,
            (
                actual_reps,
                error,
                error_percentage,
                user_id,
                str(target_week_start)
            )
        )

    return True
