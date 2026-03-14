import sqlite3

conn = sqlite3.connect("apartment.db")
cursor = conn.cursor()

# USERS
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    password TEXT,
    flat TEXT,
    phone TEXT
               
)
""")

# TECHNICIANS
cursor.execute("""
CREATE TABLE IF NOT EXISTS technicians (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    skill TEXT,
    status TEXT,
    technician_ phone TEXT
)
""")

# COMPLAINTS
cursor.execute("""
CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT,
    description TEXT,
    status TEXT,
    technician TEXT,
    technician_phone TEXT,
    user_id INTEGER,
    created_time DATETIME DEFAULT CURRENT_TIMESTAMP
    
               
               
)
""")

# NOTIFICATIONS
cursor.execute("""
CREATE TABLE notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message TEXT,
    type TEXT,
    created_time DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()
conn.close()

print(" Database & tables created")