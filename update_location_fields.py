#!/usr/bin/env python3
"""
Database migration script to add additional location fields to Crop model
"""

from app import app, db
from sqlalchemy import text

def add_additional_location_fields():
    """Add photo_accuracy and photo_timestamp columns to Crop table"""
    with app.app_context():
        try:
            # Check if columns already exist
            inspector = db.inspect(db.engine)
            columns = [column['name'] for column in inspector.get_columns('crop')]
            
            if 'photo_accuracy' not in columns:
                print("Adding photo_accuracy column...")
                db.session.execute(text("ALTER TABLE crop ADD COLUMN photo_accuracy FLOAT"))
                print("photo_accuracy column added")
            else:
                print("photo_accuracy column already exists")
            
            if 'photo_timestamp' not in columns:
                print("Adding photo_timestamp column...")
                db.session.execute(text("ALTER TABLE crop ADD COLUMN photo_timestamp DATETIME"))
                print("photo_timestamp column added")
            else:
                print("photo_timestamp column already exists")
            
            db.session.commit()
            print("Additional location fields migration completed successfully!")
            
        except Exception as e:
            print(f"Migration failed: {e}")
            db.session.rollback()

if __name__ == "__main__":
    add_additional_location_fields()
