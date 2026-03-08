from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routes import auth, jobs, resumes, ranking, chatbot

app = FastAPI(
    title="AI Resume Analyzer",
    description="A comprehensive AI-powered resume analyzer and job matching platform",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="c:/Users/akshay/Desktop/ai-resume-analyzer/static"), name="static")

# Setup templates
templates = Jinja2Templates(directory="c:/Users/akshay/Desktop/ai-resume-analyzer/templates")

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

# Include routers
app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(resumes.router)
app.include_router(ranking.router)
app.include_router(chatbot.router)

# Job skills for the simple analyzer (legacy)
job_skills = [
    "python",
    "machine learning",
    "pandas",
    "sql",
    "docker",
    "javascript",
    "react",
    "angular",
    "vue",
    "node.js",
    "django",
    "flask",
    "fastapi",
    "aws",
    "gcp",
    "azure",
    "git",
    "docker",
    "kubernetes",
    "sql",
    "mongodb",
    "postgresql",
    "mysql",
    "redis",
    "data analysis",
    "data science",
    "deep learning",
    "tensorflow",
    "pytorch",
    "scikit-learn",
    "nlp",
    "computer vision"
]

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/jobs", response_class=HTMLResponse)
async def jobs_page(request: Request):
    return templates.TemplateResponse("jobs.html", {"request": request})

@app.get("/resumes", response_class=HTMLResponse)
async def resumes_page(request: Request):
    return templates.TemplateResponse("resumes.html", {"request": request})

@app.get("/ranking/{job_id}", response_class=HTMLResponse)
async def ranking_page(request: Request, job_id: int):
    return templates.TemplateResponse("ranking.html", {"request": request, "job_id": job_id})

@app.get("/chatbot", response_class=HTMLResponse)
async def chatbot_page(request: Request):
    return templates.TemplateResponse("chatbot.html", {"request": request})

# Legacy analyze endpoint - works without login
@app.post("/analyze", response_class=HTMLResponse)
async def analyze_resume(request: Request, file: UploadFile = File(...)):
    from app.resume_parser import extract_text_from_pdf, extract_skills
    from app.matcher import match_skills
    
    # Save uploaded file temporarily
    import tempfile
    import os
    
    # Validate file type
    if not file.filename.endswith('.pdf'):
        return templates.TemplateResponse("index.html", {
            "request": request,
            "error": "Please upload a PDF file",
            "resume_skills": [],
            "matched": [],
            "missing": job_skills,
            "score": 0
        })
    
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        # Extract text and skills
        with open(tmp_path, 'rb') as f:
            text = extract_text_from_pdf(f)
            resume_skills = extract_skills(text)
        
        # Match against job skills
        score, matched, missing = match_skills(resume_skills, job_skills)
        
        # Return the same page with results
        return templates.TemplateResponse("index.html", {
            "request": request,
            "resume_skills": resume_skills,
            "matched": matched,
            "missing": missing,
            "score": score
        })
    except Exception as e:
        print(f"Error analyzing resume: {e}")
        return templates.TemplateResponse("index.html", {
            "request": request,
            "error": f"Error analyzing resume: {str(e)}",
            "resume_skills": [],
            "matched": [],
            "missing": job_skills,
            "score": 0
        })
    finally:
        # Clean up temp file
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

