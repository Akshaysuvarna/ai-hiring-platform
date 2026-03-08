from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    full_name = Column(String)
    role = Column(String, default="candidate")  # "candidate" or "employer"
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    jobs = relationship("Job", back_populates="employer")
    resumes = relationship("Resume", back_populates="user")

class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    company = Column(String)
    description = Column(Text)
    required_skills = Column(Text)  # Stored as comma-separated
    location = Column(String)
    salary_range = Column(String)
    job_type = Column(String)  # Full-time, Part-time, Contract
    created_at = Column(DateTime, default=datetime.utcnow)
    employer_id = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    employer = relationship("User", back_populates="jobs")
    resumes = relationship("Resume", back_populates="job")

class Resume(Base):
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    file_path = Column(String)
    extracted_text = Column(Text)
    extracted_skills = Column(Text)  # Stored as comma-separated
    match_score = Column(Float, default=0.0)
    rank = Column(Integer, default=0)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    
    user_id = Column(Integer, ForeignKey("users.id"))
    job_id = Column(Integer, ForeignKey("jobs.id"))
    
    # Relationships
    user = relationship("User", back_populates="resumes")
    job = relationship("Job", back_populates="resumes")

