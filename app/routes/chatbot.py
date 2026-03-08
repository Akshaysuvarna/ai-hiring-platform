from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from app.database import get_db
from app.models import User, Job, Resume
from app.auth import get_current_user, get_current_user_optional

router = APIRouter(prefix="/chatbot", tags=["AI Chatbot"])

# Simple Q&A knowledge base
KNOWLEDGE_BASE = {
    "how to upload resume": "To upload a resume: 1) Go to Jobs section, 2) Find a job you're interested in, 3) Click on the job, 4) Use the upload button to attach your PDF resume.",
    "how to post job": "To post a job: 1) Log in as an employer, 2) Go to Post Job section, 3) Fill in job details like title, description, required skills, 4) Click Submit.",
    "how ranking works": "The AI Resume Ranking system analyzes resumes by: 1) Extracting skills from PDF, 2) Comparing with job requirements, 3) Calculating match percentage, 4) Ranking candidates by score.",
    "what skills are detected": "The system detects skills like: Python, SQL, Machine Learning, Data Analysis, Pandas, NumPy, TensorFlow, Flask, Django, Docker, AWS, and more.",
    "match score": "Match score is calculated by comparing your skills with job requirements. Higher score = more relevant skills. Aim for 70%+ for best chances!",
    "employer features": "Employers can: Post jobs, View uploaded resumes, Rank candidates by AI score, Get insights on candidate pool, Contact best matches.",
    "candidate features": "Candidates can: Browse available jobs, Upload resumes to specific jobs, View their match scores, Track their applications.",
    "reset password": "Password reset feature is coming soon. Currently, please contact support if you've forgotten your password.",
    "contact": "You can reach us at support@airesumeanalyzer.com for any queries.",
    "pricing": "The AI Resume Analyzer is currently free to use! Stay tuned for premium features."
}

class ChatMessage(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    suggestions: List[str] = []

class ChatHistory(BaseModel):
    job_id: Optional[int] = None

@router.post("/chat", response_model=ChatResponse)
def chat_with_bot(
    message: ChatMessage,
    current_user: User = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    user_message = message.message.lower().strip()
    
    # Simple keyword matching
    response = None
    suggestions = []
    
    # Check for greetings
    if any(greet in user_message for greet in ["hello", "hi", "hey", "greetings"]):
        response = "Hello! I'm your AI Resume Analyzer assistant. How can I help you today? You can ask me about uploading resumes, posting jobs, or how the ranking works!"
        suggestions = ["How to upload resume?", "How ranking works?", "What skills are detected?"]
    
    # Check knowledge base
    elif "upload" in user_message and "resume" in user_message:
        response = KNOWLEDGE_BASE["how to upload resume"]
        suggestions = ["How ranking works?", "What skills are detected?", "Employer features?"]
    
    elif "post" in user_message and "job" in user_message:
        response = KNOWLEDGE_BASE["how to post job"]
        suggestions = ["How to upload resume?", "Employer features?", "Pricing?"]
    
    elif "rank" in user_message or "ranking" in user_message:
        response = KNOWLEDGE_BASE["how ranking works"]
        suggestions = ["Match score?", "What skills are detected?", "Employer features?"]
    
    elif "skill" in user_message:
        response = KNOWLEDGE_BASE["what skills are detected"]
        suggestions = ["How ranking works?", "Match score?", "Candidate features?"]
    
    elif "match" in user_message or "score" in user_message:
        response = KNOWLEDGE_BASE["match score"]
        suggestions = ["How ranking works?", "What skills are detected?"]
    
    elif "employer" in user_message or "company" in user_message:
        response = KNOWLEDGE_BASE["employer features"]
        suggestions = ["Candidate features?", "How to post job?"]
    
    elif "candidate" in user_message or "job seeker" in user_message:
        response = KNOWLEDGE_BASE["candidate features"]
        suggestions = ["How to upload resume?", "Match score?"]
    
    elif "reset" in user_message or "forgot" in user_message or "password" in user_message:
        response = KNOWLEDGE_BASE["reset password"]
        suggestions = ["Contact?", "Pricing?"]
    
    elif "contact" in user_message or "support" in user_message:
        response = KNOWLEDGE_BASE["contact"]
        suggestions = ["Pricing?", "Reset password?"]
    
    elif "price" in user_message or "pricing" in user_message or "cost" in user_message or "free" in user_message:
        response = KNOWLEDGE_BASE["pricing"]
        suggestions = ["Contact?", "Employer features?"]
    
    elif any(thank in user_message for thank in ["thank", "thanks", "appreciate"]):
        response = "You're welcome! Feel free to ask if you have more questions. Good luck with your job search or hiring!"
        suggestions = ["How to upload resume?", "How ranking works?"]
    
    elif "bye" in user_message or "goodbye" in user_message:
        response = "Goodbye! Thank you for using AI Resume Analyzer. Don't hesitate to return if you have more questions!"
        suggestions = []
    
    else:
        response = "I'm not sure I understand that. Here are some things I can help with:"
        suggestions = ["How to upload resume?", "How ranking works?", "What skills are detected?", "Pricing?"]
    
    return {
        "response": response,
        "suggestions": suggestions
    }

@router.get("/suggestions")
def get_suggestions():
    """Get suggested questions"""
    return {
        "suggestions": [
            "How to upload resume?",
            "How ranking works?",
            "What skills are detected?",
            "Match score?",
            "Pricing?"
        ]
    }

@router.get("/job-insights/{job_id}")
def get_job_chat_insights(
    job_id: int,
    current_user: User = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """Get AI insights about a specific job's candidate pool"""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    resumes = db.query(Resume).filter(Resume.job_id == job_id).all()
    
    if not resumes:
        return {
            "job_title": job.title,
            "message": "No resumes have been uploaded yet for this position.",
            "action": "Encourage candidates to apply!"
        }
    
    scores = [r.match_score for r in resumes]
    avg_score = sum(scores) / len(scores)
    
    # Get top candidates
    top_resumes = sorted(resumes, key=lambda x: x.match_score, reverse=True)[:3]
    top_candidates = []
    for r in top_resumes:
        user = db.query(User).filter(User.id == r.user_id).first()
        top_candidates.append({
            "name": user.full_name if user else "Unknown",
            "score": r.match_score
        })
    
    return {
        "job_title": job.title,
        "company": job.company,
        "total_applications": len(resumes),
        "average_match": round(avg_score, 1),
        "top_candidates": top_candidates,
        "insight": f"This position has {len(resumes)} applicants with an average match score of {avg_score:.1f}%. The top candidate has a {max(scores):.1f}% match!"
    }

