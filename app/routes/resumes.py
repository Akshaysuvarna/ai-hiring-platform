from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from app.database import get_db
from app.models import User, Job, Resume
from app.auth import get_current_user
from app.resume_parser import extract_text_from_pdf, extract_skills
from app.matcher import match_skills
import os
from datetime import datetime
import shutil

router = APIRouter(prefix="/resumes", tags=["Resumes"])

# Ensure upload directory exists
UPLOAD_DIR = "c:/Users/akshay/Desktop/ai-resume-analyzer/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class ResumeResponse(BaseModel):
    id: int
    filename: str
    extracted_skills: str
    match_score: float
    rank: int
    uploaded_at: datetime
    
    class Config:
        from_attributes = True

@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    job_id: int = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Validate job exists
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Validate file is PDF
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Save file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Extract text and skills
    try:
        with open(file_path, "rb") as f:
            text = extract_text_from_pdf(f)
            skills = extract_skills(text)
    except Exception as e:
        # Clean up file if extraction fails
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=400, detail=f"Failed to extract text from PDF: {str(e)}")
    
    # Calculate match score
    job_skills = [s.strip().lower() for s in job.required_skills.split(',')]
    score, matched, missing = match_skills(skills, job_skills)
    
    # Save resume to database
    new_resume = Resume(
        filename=file.filename,
        file_path=file_path,
        extracted_text=text,
        extracted_skills=",".join(skills),
        match_score=score,
        user_id=current_user.id,
        job_id=job_id
    )
    
    db.add(new_resume)
    db.commit()
    db.refresh(new_resume)
    
    return {
        "message": "Resume uploaded successfully",
        "resume_id": new_resume.id,
        "filename": new_resume.filename,
        "extracted_skills": skills,
        "match_score": score,
        "matched_skills": matched,
        "missing_skills": missing
    }

@router.get("/job/{job_id}", response_model=List[ResumeResponse])
def get_job_resumes(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Check if user owns the job
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.employer_id != current_user.id and current_user.role != "employer":
        raise HTTPException(status_code=403, detail="Not authorized to view these resumes")
    
    resumes = db.query(Resume).filter(Resume.job_id == job_id).order_by(Resume.match_score.desc()).all()
    return resumes

@router.get("/my-resumes", response_model=List[ResumeResponse])
def get_my_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.uploaded_at.desc()).all()
    return resumes

@router.get("/{resume_id}")
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    job = db.query(Job).filter(Job.id == resume.job_id).first()
    
    return {
        "id": resume.id,
        "filename": resume.filename,
        "extracted_skills": resume.extracted_skills.split(',') if resume.extracted_skills else [],
        "match_score": resume.match_score,
        "uploaded_at": resume.uploaded_at,
        "job_title": job.title if job else "Unknown",
        "company": job.company if job else "Unknown"
    }

@router.delete("/{resume_id}")
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    # Only owner can delete
    if resume.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this resume")
    
    # Delete file
    if os.path.exists(resume.file_path):
        os.remove(resume.file_path)
    
    db.delete(resume)
    db.commit()
    
    return {"message": "Resume deleted successfully"}

