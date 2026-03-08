import PyPDF2

def extract_text_from_pdf(file):

    reader = PyPDF2.PdfReader(file)
    text = ""

    for page in reader.pages:
        text += page.extract_text()

    return text.lower()


def extract_skills(text):

    skills = [
        "python","sql","machine learning","deep learning",
        "data analysis","pandas","numpy","tensorflow",
        "flask","django","fastapi","docker","aws",
        "power bi","tableau","excel","statistics"
    ]

    found = []

    for skill in skills:
        if skill in text:
            found.append(skill)

    return found