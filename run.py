#!/usr/bin/env python3
"""
Marketing Persona AI - Application Runner

This script initializes the database and starts the Streamlit application.
"""

import os
import sys
from database.connection import init_database

def main():
    """Initialize database and run the application"""
    
    print("🎯 Marketing Persona AI - Starting Application")
    print("=" * 50)
    
    # Initialize database
    print("📊 Initializing database...")
    try:
        init_database()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        print("Please check your DATABASE_URL configuration")
        sys.exit(1)
    
    # Check required environment variables
    required_vars = ['DATABASE_URL']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        print("Please copy .env.example to .env and configure your settings")
        sys.exit(1)
    
    # Optional environment checks
    optional_vars = {
        'OPENAI_API_KEY': 'AI persona generation will use mock data',
        'STRIPE_SECRET_KEY': 'Subscription billing will be disabled',
        'SMTP_USERNAME': 'Email verification will be disabled'
    }
    
    print("\n🔧 Configuration Status:")
    for var, message in optional_vars.items():
        if os.getenv(var):
            print(f"✅ {var}: Configured")
        else:
            print(f"⚠️ {var}: Not configured - {message}")
    
    print("\n🚀 Starting Streamlit application...")
    print("📱 Access the app at: http://localhost:8501")
    print("🛑 Press Ctrl+C to stop the application")
    print("=" * 50)
    
    # Start Streamlit
    os.system("streamlit run app.py --server.port=8501 --server.address=0.0.0.0")

if __name__ == "__main__":
    main() 