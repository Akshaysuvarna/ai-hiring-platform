def match_skills(resume_skills, job_skills):

    matched = list(set(resume_skills) & set(job_skills))

    score = (len(matched) / len(job_skills)) * 100

    missing = list(set(job_skills) - set(resume_skills))

    return score, matched, missing