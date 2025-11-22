# ============================================================
# db.py — Database Utility Module for Railway Booking System
# ============================================================

import mysql.connector
from mysql.connector import Error

# ------------------------------------------------------------
# Database Configuration (update these if needed)
# ------------------------------------------------------------
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'varun2005',  # <-- replace with your MySQL password
    'database': 'railway_booking'
}

# ------------------------------------------------------------
# Get Database Connection
# ------------------------------------------------------------
def get_conn():
    """Establish and return a new database connection."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        if conn.is_connected():
            return conn
    except Error as e:
        print(f"❌ Database connection failed: {e}")
        raise
    return None

# ------------------------------------------------------------
# Fetch All Rows (SELECT)
# ------------------------------------------------------------
def fetch_all(query, params=None):
    """Execute a SELECT query and return all rows."""
    conn = None
    cur = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(query, params or ())
        rows = cur.fetchall()
        return rows
    except Error as e:
        print(f"⚠️ Error fetching data: {e}")
        return []
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

# ------------------------------------------------------------
# Execute a Query (INSERT / UPDATE / DELETE)
# ------------------------------------------------------------
def execute_query(query, params=None):
    """Execute INSERT, UPDATE, or DELETE query safely."""
    conn = None
    cur = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(query, params or ())
        conn.commit()
    except Error as e:
        print(f"⚠️ Query execution failed: {e}")
        if conn:
            conn.rollback()
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

# ------------------------------------------------------------
# Execute a Single Value Query (e.g., SELECT COUNT)
# ------------------------------------------------------------
def fetch_one_value(query, params=None):
    """Execute a query and return a single scalar value."""
    conn = None
    cur = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(query, params or ())
        result = cur.fetchone()
        return result[0] if result else None
    except Error as e:
        print(f"⚠️ Error fetching single value: {e}")
        return None
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
