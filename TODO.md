# AI Resume Analyzer - Implementation Plan

## Step 1: Database & User Login
- [ ] Set up SQLite database with SQLAlchemy
- [ ] Create User model (id, email, password_hash, name, role)
- [ ] Create Auth endpoints (register, login, logout)
- [ ] Implement JWT token authentication
- [ ] Create login/register templates

## Step 2: Job Posting System
- [ ] Create Job model (id, title, description, required_skills, company, created_by)
- [ ] Create Job CRUD endpoints
- [ ] Create job listing and detail templates

## Step 3: Resume Upload System
- [ ] Create Resume model (id, user_id, job_id, file_path, uploaded_at)
- [ ] Update resume upload to associate with jobs
- [ ] Create resume management templates

## Step 4: AI Resume Ranking
- [ ] Enhance matcher.py with ranking algorithm
- [ ] Create ranking endpoint
- [ ] Display ranked resumes for each job

## Step 5: AI Chatbot
- [ ] Create chatbot endpoint
- [ ] Implement simple Q&A bot
- [ ] Create chat interface template

## Tech Stack
- Backend: FastAPI
- Database: SQLite with SQLAlchemy
- Auth: JWT tokens
- Frontend: Jinja2 templates
- AI: Local ML (scikit-learn)

