#!/usr/bin/env python3
"""
Database migration script to add location fields to Crop model
"""

from app import app, db
from sqlalchemy import text

def add_location_fields():
    """Add photo_latitude and photo_longitude columns to Crop table"""
    with app.app_context():
        try:
            # Check if columns already exist
            inspector = db.inspect(db.engine)
            columns = [column['name'] for column in inspector.get_columns('crop')]
            
            if 'photo_latitude' not in columns:
                print("Adding photo_latitude column...")
                db.session.execute(text("ALTER TABLE crop ADD COLUMN photo_latitude FLOAT"))
                print("photo_latitude column added")
            else:
                print("photo_latitude column already exists")
            
            if 'photo_longitude' not in columns:
                print("Adding photo_longitude column...")
                db.session.execute(text("ALTER TABLE crop ADD COLUMN photo_longitude FLOAT"))
                print("photo_longitude column added")
            else:
                print("photo_longitude column already exists")
            
            db.session.commit()
            print("Database migration completed successfully!")
            
        except Exception as e:
            print(f"Migration failed: {e}")
            db.session.rollback()

if __name__ == "__main__":
    add_location_fields()
