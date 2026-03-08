"""
Script to create admin user and recruiter users
Run this once to create the admin account
"""
import sys
import os

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, init_db
from app.models import User
from app.auth import get_password_hash

def create_admin_user():
    # Initialize database
    init_db()
    
    db = SessionLocal()
    
    try:
        # Check if admin already exists
        admin = db.query(User).filter(User.username == "admin").first()
        
        if admin:
            print("Admin user already exists!")
            print(f"Admin credentials:")
            print(f"  Username: admin")
            print(f"  Password: admin123")
            return
        
        # Create admin user with hashed password
        admin_user = User(
            email="admin@airesume.com",
            username="admin",
            hashed_password=get_password_hash("admin123"),
            full_name="System Administrator",
            role="admin"
        )
        
        db.add(admin_user)
        
        # Create a recruiter user for agents/workers
        recruiter = db.query(User).filter(User.username == "recruiter").first()
        
        if not recruiter:
            recruiter_user = User(
                email="recruiter@airesume.com",
                username="recruiter",
                hashed_password=get_password_hash("recruiter123"),
                full_name="HR Recruiter",
                role="recruiter"
            )
            db.add(recruiter_user)
        
        db.commit()
        
        print("Admin user created successfully!")
        print("\nLogin Credentials:")
        print("=" * 40)
        print("ADMIN ACCOUNT:")
        print("  Username: admin")
        print("  Password: admin123")
        print("\nRECRUITER ACCOUNT:")
        print("  Username: recruiter")
        print("  Password: recruiter123")
        print("=" * 40)
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_admin_user()
