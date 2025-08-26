"""
Database initialization script for anomaly detection service
"""

import sqlite3
import os

def init_database():
    """Initialize the database with tables and sample data"""
    
    # Database path
    db_path = os.getenv("DATABASE_PATH", "anomaly_detection.db")
    
    print(f"Initializing database at: {db_path}")
    
    # Create connection
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    try:
        # Read and execute registrations.sql
        print("Creating registrations table and inserting data...")
        with open('sql/registrations.sql', 'r') as f:
            registrations_sql = f.read()
        
        conn.executescript(registrations_sql)

        
        # Read and execute anomaly_thresholds_db.sql
        print("Creating anomaly_thresholds table and calculating thresholds...")
        with open('sql/anomaly_thresholds_db.sql', 'r') as f:
            thresholds_sql = f.read()
        
        conn.executescript(thresholds_sql)      
        conn.commit()
        print("\nDatabase initialization completed successfully!")
        
    except Exception as e:
        print(f"Error initializing database: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    init_database()
