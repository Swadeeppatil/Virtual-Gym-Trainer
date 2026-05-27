import sqlite3
import os
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_dir="database", db_name="fitness_tracker.db"):
        self.db_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), db_dir)
        os.makedirs(self.db_dir, exist_ok=True)
        self.db_path = os.path.join(self.db_dir, db_name)
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Create Users Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                weight REAL DEFAULT 70.0,
                height REAL DEFAULT 175.0,
                age INTEGER DEFAULT 25,
                gender TEXT DEFAULT 'Other',
                level TEXT DEFAULT 'Beginner',
                goal TEXT DEFAULT 'Fat Loss',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            # Create Workouts Log Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS workouts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                exercise_name TEXT NOT NULL,
                reps INTEGER DEFAULT 0,
                sets INTEGER DEFAULT 0,
                duration INTEGER DEFAULT 0, -- in seconds
                calories REAL DEFAULT 0.0,
                accuracy_score REAL DEFAULT 0.0,
                intensity TEXT DEFAULT 'Medium',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """)

            # Create Daily Goals Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                calorie_goal REAL DEFAULT 500.0,
                workout_duration_goal INTEGER DEFAULT 1800, -- in seconds
                reps_goal INTEGER DEFAULT 100,
                date TEXT UNIQUE, -- YYYY-MM-DD
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """)
            conn.commit()

    def add_user(self, name, weight=70.0, height=175.0, age=25, gender='Other', level='Beginner', goal='Fat Loss'):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO users (name, weight, height, age, gender, level, goal)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (name, weight, height, age, gender, level, goal))
                conn.commit()
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            # User already exists, return the existing user's ID
            return self.get_user_id(name)

    def get_user_id(self, name):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE name = ?", (name,))
            row = cursor.fetchone()
            return row[0] if row else None

    def get_user(self, user_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                return {
                    "id": row[0],
                    "name": row[1],
                    "weight": row[2],
                    "height": row[3],
                    "age": row[4],
                    "gender": row[5],
                    "level": row[6],
                    "goal": row[7],
                    "created_at": row[8]
                }
            return None

    def get_all_users(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM users")
            return cursor.fetchall()

    def update_user(self, user_id, name, weight, height, age, gender, level, goal):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                UPDATE users
                SET name = ?, weight = ?, height = ?, age = ?, gender = ?, level = ?, goal = ?
                WHERE id = ?
                """, (name, weight, height, age, gender, level, goal, user_id))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False

    def log_workout(self, user_id, exercise_name, reps, sets, duration, calories, accuracy_score, intensity="Medium"):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO workouts (user_id, exercise_name, reps, sets, duration, calories, accuracy_score, intensity)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_id, exercise_name, reps, sets, duration, calories, accuracy_score, intensity))
            conn.commit()
            return cursor.lastrowid

    def get_workout_history(self, user_id, limit=50):
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM workouts 
            WHERE user_id = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
            """, (user_id, limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_daily_summary(self, user_id, date_str=None):
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Get total reps, duration, calories, workouts
            cursor.execute("""
            SELECT 
                COUNT(*), 
                SUM(reps), 
                SUM(duration), 
                SUM(calories), 
                AVG(accuracy_score) 
            FROM workouts 
            WHERE user_id = ? AND date(timestamp) = date(?)
            """, (user_id, date_str))
            row = cursor.fetchone()
            
            # Get daily goals
            cursor.execute("""
            SELECT calorie_goal, workout_duration_goal, reps_goal 
            FROM goals 
            WHERE user_id = ? AND date = ?
            """, (user_id, date_str))
            goal_row = cursor.fetchone()
            
            goals = {
                "calorie_goal": goal_row[0] if goal_row else 500.0,
                "duration_goal": goal_row[1] if goal_row else 1800,
                "reps_goal": goal_row[2] if goal_row else 100
            }
            
            return {
                "workouts_count": row[0] or 0,
                "total_reps": row[1] or 0,
                "total_duration": row[2] or 0,
                "total_calories": round(row[3] or 0.0, 1),
                "avg_accuracy": round(row[4] or 0.0, 1),
                "goals": goals
            }

    def set_daily_goal(self, user_id, calorie_goal, duration_goal, reps_goal, date_str=None):
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO goals (user_id, calorie_goal, workout_duration_goal, reps_goal, date)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET
                calorie_goal = excluded.calorie_goal,
                workout_duration_goal = excluded.workout_duration_goal,
                reps_goal = excluded.reps_goal
            """, (user_id, calorie_goal, duration_goal, reps_goal, date_str))
            conn.commit()

    def get_weekly_calories(self, user_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT strftime('%w', timestamp) as day_of_week, SUM(calories)
            FROM workouts
            WHERE user_id = ? AND timestamp >= date('now', '-6 days')
            GROUP BY day_of_week
            """, (user_id,))
            # Returns list of (day_of_week_str, calories_sum)
            # Day 0 = Sunday, 1 = Monday, etc.
            results = {str(i): 0.0 for i in range(7)}
            for row in cursor.fetchall():
                results[row[0]] = row[1] or 0.0
            return results
