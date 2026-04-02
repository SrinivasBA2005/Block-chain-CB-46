#!/usr/bin/env python3
"""
Database migration script to add new columns for multiple locations and UPI support
"""

import sqlite3
import sys
import os

def migrate_database():
    """Add new columns to existing database"""
    db_path = 'instance/agri_supply_chain.db'
    
    if not os.path.exists(db_path):
        print(f"Database file {db_path} not found!")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if additional_locations column exists
        cursor.execute("PRAGMA table_info(user)")
        columns = [column[1] for column in cursor.fetchall()]
        
        # Add additional_locations column if it doesn't exist
        if 'additional_locations' not in columns:
            print("Adding additional_locations column...")
            cursor.execute("ALTER TABLE user ADD COLUMN additional_locations TEXT")
            print("additional_locations column added")
        else:
            print("additional_locations column already exists")
        
        # Add upi_id column if it doesn't exist
        if 'upi_id' not in columns:
            print("Adding upi_id column...")
            cursor.execute("ALTER TABLE user ADD COLUMN upi_id VARCHAR(50)")
            print("upi_id column added")
        else:
            print("upi_id column already exists")
        
        # Check ConsumerRequest table for additional_preferred_locations
        cursor.execute("PRAGMA table_info(consumer_request)")
        consumer_columns = [column[1] for column in cursor.fetchall()]
        
        if 'additional_preferred_locations' not in consumer_columns:
            print("Adding additional_preferred_locations column to consumer_request...")
            cursor.execute("ALTER TABLE consumer_request ADD COLUMN additional_preferred_locations TEXT")
            print("additional_preferred_locations column added to consumer_request")
        else:
            print("additional_preferred_locations column already exists in consumer_request")
        
        # Commit changes
        conn.commit()
        print("\nDatabase migration completed successfully!")
        return True
        
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return False
    except Exception as e:
        print(f"Migration error: {e}")
        return False
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("Starting database migration...")
    success = migrate_database()
    
    if success:
        print("\nMigration completed! You can now restart the Flask application.")
    else:
        print("\nMigration failed! Please check the error messages above.")
        sys.exit(1)
