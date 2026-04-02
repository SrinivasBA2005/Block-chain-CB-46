#!/usr/bin/env python3
"""
Setup script for AgriSupplyChain Platform
This script helps set up the environment and initialize the database
"""

import os
import sys
import subprocess
import sqlite3
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"   Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version}")
    return True

def check_ganache_connection():
    """Check if Ganache is running"""
    try:
        import web3
        from web3 import Web3
        
        w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))
        if w3.is_connected():
            print("✅ Ganache is running and connected")
            print(f"   Chain ID: {w3.eth.chain_id}")
            print(f"   Latest Block: {w3.eth.block_number}")
            return True
        else:
            print("❌ Ganache is not running")
            return False
    except ImportError:
        print("⚠️  Web3.py not installed yet")
        return False
    except Exception as e:
        print(f"❌ Error connecting to Ganache: {e}")
        return False

def install_dependencies():
    """Install required Python packages"""
    print("📦 Installing dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        return False

def create_directories():
    """Create necessary directories"""
    directories = [
        "static/uploads",
        "static/css",
        "static/js",
        "templates"
    ]
    
    for directory in directories:
        try:
            Path(directory).mkdir(parents=True, exist_ok=True)
            print(f"✅ Directory created/verified: {directory}")
        except Exception as e:
            print(f"❌ Error creating directory {directory}: {e}")
            return False
    
    return True

def initialize_database():
    """Initialize the SQLite database"""
    try:
        from app import app, db
        
        with app.app_context():
            db.create_all()
            print("✅ Database initialized successfully")
            
            # Check if database file exists
            if os.path.exists("agri_supply_chain.db"):
                size = os.path.getsize("agri_supply_chain.db")
                print(f"   Database file size: {size} bytes")
            
        return True
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        return False

def create_env_file():
    """Create .env file if it doesn't exist"""
    env_file = Path(".env")
    if not env_file.exists():
        try:
            with open(env_file, "w") as f:
                f.write("""# AgriSupplyChain Environment Variables
SECRET_KEY=agri_supply_chain_secret_key_2024_change_in_production
DATABASE_URL=sqlite:///agri_supply_chain.db
GANACHE_URL=http://127.0.0.1:7545
FLASK_ENV=development
""")
            print("✅ .env file created")
            print("   ⚠️  Remember to change SECRET_KEY in production!")
        except Exception as e:
            print(f"❌ Error creating .env file: {e}")
            return False
    else:
        print("✅ .env file already exists")
    
    return True

def run_setup():
    """Run the complete setup process"""
    print("🚀 AgriSupplyChain Setup Script")
    print("=" * 50)
    
    # Step 1: Check Python version
    if not check_python_version():
        return False
    
    # Step 2: Create directories
    if not create_directories():
        return False
    
    # Step 3: Install dependencies
    if not install_dependencies():
        return False
    
    # Step 4: Create .env file
    if not create_env_file():
        return False
    
    # Step 5: Initialize database
    if not initialize_database():
        return False
    
    # Step 6: Check Ganache connection
    ganache_ok = check_ganache_connection()
    
    print("\n" + "=" * 50)
    print("🎉 Setup Complete!")
    print("\n📋 Next Steps:")
    print("1. Ensure Ganache is running on http://127.0.0.1:7545")
    if not ganache_ok:
        print("   ⚠️  Start Ganache before running the application")
    print("2. Run the application: python app.py")
    print("3. Open your browser to: http://localhost:5000")
    print("4. Register as a farmer or consumer")
    print("\n📚 For more information, see README.md")
    
    return True

def main():
    """Main entry point"""
    try:
        success = run_setup()
        if not success:
            print("\n❌ Setup failed. Please check the error messages above.")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
