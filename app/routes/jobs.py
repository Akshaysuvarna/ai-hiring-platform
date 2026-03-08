
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from app.database import get_db
from app.models import User, Job, Resume
from app.auth import get_current_user
from app.resume_parser import extract_text_from_pdf, extract_skills
from app.matcher import match_skills
from fastapi.templating import Jinja2Templates
import os
from datetime import datetime

router = APIRouter(prefix="/jobs", tags=["Jobs"])

# Setup templates
templates = Jinja2Templates(directory="c:/Users/akshay/Desktop/ai-resume-analyzer/templates")

# Pydantic schemas
class JobCreate(BaseModel):
    title: str
    company: str
    description: str
    required_skills: str  # Comma-separated
    location: Optional[str] = None
    salary_range: Optional[str] = None
    job_type: Optional[str] = "Full-time"

class JobResponse(BaseModel):
    id: int
    title: str
    company: str
    description: str
    required_skills: str
    location: Optional[str]
    salary_range: Optional[str]
    job_type: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

class JobDetailResponse(JobResponse):
    employer_id: int
    employer_name: str

class ResumeUpload(BaseModel):
    job_id: int

# Page route for new job form - MUST be before /{job_id} route
@router.get("/new", response_class=HTMLResponse)
async def new_job_page(request: Request):
    return templates.TemplateResponse("job_form.html", {"request": request})

# Page route for job detail - MUST be before /{job_id} route
@router.get("/page/{job_id}", response_class=HTMLResponse)
async def job_detail_page(request: Request, job_id: int):
    return templates.TemplateResponse("job_detail.html", {"request": request, "job_id": job_id})

@router.post("/", response_model=JobResponse)
def create_job(job: JobCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "employer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only employers can post jobs"
        )
    
    new_job = Job(
        title=job.title,
        company=job.company,
        description=job.description,
        required_skills=job.required_skills,
        location=job.location,
        salary_range=job.salary_range,
        job_type=job.job_type,
        employer_id=current_user.id
    )
    
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    
    return new_job

@router.get("/", response_model=List[JobResponse])
def list_jobs(
    skip: int = 0, 
    limit: int = 20, 
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Job).order_by(Job.created_at.desc())
    
    if search:
        query = query.filter(
            (Job.title.contains(search)) | 
            (Job.company.contains(search)) |
            (Job.description.contains(search))
        )
    
    jobs = query.offset(skip).limit(limit).all()
    return jobs

@router.get("/{job_id}", response_model=JobDetailResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "description": job.description,
        "required_skills": job.required_skills,
        "location": job.location,
        "salary_range": job.salary_range,
        "job_type": job.job_type,
        "created_at": job.created_at,
        "employer_id": job.employer_id,
        "employer_name": job.employer.full_name if job.employer else "Unknown"
    }

@router.put("/{job_id}", response_model=JobResponse)
def update_job(job_id: int, job: JobCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db_job = db.query(Job).filter(Job.id == job_id).first()
    
    if not db_job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if db_job.employer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this job")
    
    db_job.title = job.title
    db_job.company = job.company
    db_job.description = job.description
    db_job.required_skills = job.required_skills
    db_job.location = job.location
    db_job.salary_range = job.salary_range
    db_job.job_type = job.job_type
    
    db.commit()
    db.refresh(db_job)
    
    return db_job

@router.delete("/{job_id}")
def delete_job(job_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.employer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this job")
    
    db.delete(job)
    db.commit()
    
    return {"message": "Job deleted successfully"}

@router.get("/my-jobs", response_model=List[JobResponse])
def get_my_jobs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != "employer":
        raise HTTPException(status_code=403, detail="Only employers can view their jobs")
    
    jobs = db.query(Job).filter(Job.employer_id == current_user.id).order_by(Job.created_at.desc()).all()
    return jobs

