import sqlite3
import os


from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

################ DATABASE SETUP FUNCTIONS ################

################ MAKING THE DATABASE TABLES ################

def db_make():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            email VARCHAR(64) UNIQUE,
            password VARCHAR(64) NOT NULL,
            account_type VARCHAR(64) NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS community_posts (
            post_title VARCHAR(64) NOT NULL,
            post_description VARCHAR(64) NOT NULL,
            post_image VARCHAR(256)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pt_sessions (
            user_id INTEGER,
            time TIMESTAMP NOT NULL,
            location VARCHAR(64) NOT NULL,
            activity VARCHAR(64) NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS diet (
            code VARCHAR(8) UNIQUE NOT NULL,
            meals TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

################ ADDING START CONTENT ################

def db_seed():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    ################ DEFAULT TEST ACCOUNTS ################

    hashed_one = generate_password_hash("1234")
    cursor.execute("""
        INSERT OR IGNORE INTO users
        (email, password, account_type)
        VALUES (?, ?, ?)
    """, ("test@test.com", hashed_one, "premium"))

    hashed_two = generate_password_hash("password")
    cursor.execute("""
        INSERT OR IGNORE INTO users
        (email, password, account_type)
        VALUES (?, ?, ?)
    """, ("free@free.com", hashed_two, "free"))

    hashed_three = generate_password_hash("abcd")
    cursor.execute("""
        INSERT OR IGNORE INTO users
        (email, password, account_type)
        VALUES (?, ?, ?)
    """, ("bob@simple.com", hashed_three, "free"))

    for i in ["HHv", "HHV", "HHO", "HHP", "HRv", "HRV", "HRO", "HRP", "LHv", "LHV", "LHO", "LHP", "LRv", "LRV", "LRO", "LRP"]:
        cursor.execute("""
        INSERT OR IGNORE INTO diet
        (code, meals)
        VALUES (?, ?)
        """, (i, "['meal 1', 'meal 2', 'meal 3']"))

    conn.commit()
    conn.close()

################ RUNNING BOTH SETUP FUNCTIONS ################

def do_both():
    db_make()
    db_seed()

################ ON RUN ################

if __name__ == "__main__":
    do_both()