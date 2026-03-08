from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from app.database import get_db
from app.models import User, Job, Resume
from app.auth import get_current_user
from app.matcher import match_skills
import numpy as np

router = APIRouter(prefix="/ranking", tags=["AI Ranking"])

class RankedResume(BaseModel):
    resume_id: int
    filename: str
    candidate_name: str
    match_score: float
    rank: int
    matched_skills: List[str]
    missing_skills: List[str]

class RankingResponse(BaseModel):
    job_id: int
    job_title: str
    company: str
    total_resumes: int
    ranked_resumes: List[RankedResume]

@router.get("/job/{job_id}", response_model=RankingResponse)
def rank_resumes(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Get job
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Check authorization
    if job.employer_id != current_user.id and current_user.role != "employer":
        raise HTTPException(status_code=403, detail="Not authorized to view rankings")
    
    # Get all resumes for this job
    resumes = db.query(Resume).filter(Resume.job_id == job_id).all()
    
    if not resumes:
        return {
            "job_id": job.id,
            "job_title": job.title,
            "company": job.company,
            "total_resumes": 0,
            "ranked_resumes": []
        }
    
    # Get job skills
    job_skills = [s.strip().lower() for s in job.required_skills.split(',')]
    
    # Rank resumes
    ranked = []
    for i, resume in enumerate(resumes):
        resume_skills = [s.strip().lower() for s in resume.extracted_skills.split(',')] if resume.extracted_skills else []
        score, matched, missing = match_skills(resume_skills, job_skills)
        
        # Get candidate name
        candidate = db.query(User).filter(User.id == resume.user_id).first()
        
        ranked.append({
            "resume_id": resume.id,
            "filename": resume.filename,
            "candidate_name": candidate.full_name if candidate else "Unknown",
            "match_score": round(score, 2),
            "rank": i + 1,
            "matched_skills": matched,
            "missing_skills": missing
        })
    
    # Sort by match score
    ranked.sort(key=lambda x: x["match_score"], reverse=True)
    
    # Update ranks in database
    for i, r in enumerate(ranked):
        resume = db.query(Resume).filter(Resume.id == r["resume_id"]).first()
        if resume:
            resume.rank = i + 1
        r["rank"] = i + 1
    
    db.commit()
    
    return {
        "job_id": job.id,
        "job_title": job.title,
        "company": job.company,
        "total_resumes": len(resumes),
        "ranked_resumes": ranked
    }

@router.get("/insights/{job_id}")
def get_ranking_insights(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get AI-powered insights about the candidate pool"""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    resumes = db.query(Resume).filter(Resume.job_id == job_id).all()
    
    if not resumes:
        return {"message": "No resumes to analyze"}
    
    job_skills = [s.strip().lower() for s in job.required_skills.split(',')]
    
    # Calculate insights
    scores = [r.match_score for r in resumes]
    avg_score = sum(scores) / len(scores)
    max_score = max(scores)
    min_score = min(scores)
    
    # Skill frequency analysis
    all_skills = {}
    for resume in resumes:
        skills = [s.strip().lower() for s in resume.extracted_skills.split(',')] if resume.extracted_skills else []
        for skill in skills:
            all_skills[skill] = all_skills.get(skill, 0) + 1
    
    top_skills = sorted(all_skills.items(), key=lambda x: x[1], reverse=True)[:10]
    
    return {
        "job_id": job.id,
        "job_title": job.title,
        "total_candidates": len(resumes),
        "average_score": round(avg_score, 2),
        "highest_score": round(max_score, 2),
        "lowest_score": round(min_score, 2),
        "top_skills_in_pool": [{"skill": s[0], "count": s[1]} for s in top_skills],
        "required_skills": job_skills,
        "insights": f"Out of {len(resumes)} candidates, the average match score is {avg_score:.1f}%. The top candidate has a {max_score:.1f}% match with {job.title} requirements."
    }

