import sys
sys.path.insert(0, '.')
from app.database import SessionLocal, init_db
from app.models import User
from app.auth import get_password_hash

init_db()
db = SessionLocal()

# Check if admin exists
admin = db.query(User).filter(User.username == "admin").first()

if admin:
    print("Admin user already exists!")
else:
    # Create admin user
    admin_user = User(
        email="admin@airesume.com",
        username="admin",
        hashed_password=get_password_hash("admin123"),
        full_name="System Administrator",
        role="admin"
    )
    db.add(admin_user)
    
    # Create recruiter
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
    print("Users created successfully!")

db.close()
