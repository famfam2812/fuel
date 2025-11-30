import sqlite3
import os

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'fuel_tracker.db')

def init_db():
    """Initialize database and create tables"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Add role column to existing users table if it doesn't exist
    try:
        cursor.execute('ALTER TABLE users ADD COLUMN role TEXT DEFAULT \'user\'')
    except sqlite3.OperationalError:
        pass  # Column already exists
    
    # Ensure frandsen is admin
    cursor.execute('''
        UPDATE users SET role = 'admin' WHERE username = 'frandsen'
    ''')
    
    # If frandsen doesn't exist yet, we'll create it in app.py on first run
    
    # Machines table - stores machines that can be fueled
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS machines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE(user_id, name)
        )
    ''')
    
    # Fuel logs table - tracks fuel taken from trailer
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fuel_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            machine_id INTEGER,
            amount REAL NOT NULL,
            unit TEXT DEFAULT 'liters',
            notes TEXT,
            logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (machine_id) REFERENCES machines (id)
        )
    ''')
    
    # Add machine_id column to existing fuel_logs table if it doesn't exist
    try:
        cursor.execute('ALTER TABLE fuel_logs ADD COLUMN machine_id INTEGER REFERENCES machines(id)')
    except sqlite3.OperationalError:
        pass  # Column already exists
    
    # Add meter_total column to existing fuel_logs table if it doesn't exist
    try:
        cursor.execute('ALTER TABLE fuel_logs ADD COLUMN meter_total REAL')
    except sqlite3.OperationalError:
        pass  # Column already exists
    
    conn.commit()
    conn.close()

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn
