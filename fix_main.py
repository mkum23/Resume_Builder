from pathlib import Path

content = '''from fastapi import FastAPI, UploadFile, File
from parsers.pdf_parser import extract_text_from_pdf
from parsers.docx_parser import extract_text_from_docx
from extractor import extract_candidate_profile, extract_jd_profile
from models import AnalyzeResponse

app = FastAPI(title="Resume Screening Agent")

@app.get("/health")
def health():
    return {"status": "OK"}


def _read_file_text(file: UploadFile, data: bytes) -> str:
    if file.filename.endswith(".pdf"):
        return extract_text_from_pdf(data)
    if file.filename.endswith(".docx"):
        return extract_text_from_docx(data)
    return ""


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(cv: UploadFile = File(...), jd: UploadFile = File(...)):
    cv_bytes = await cv.read()
    jd_bytes = await jd.read()

    cv_text = _read_file_text(cv, cv_bytes)
    jd_text = _read_file_text(jd, jd_bytes)

    candidate = extract_candidate_profile(cv_text)
    jd_profile = extract_jd_profile(jd_text)

    warnings = []
    if not cv_text:
        warnings.append("CV text extraction returned empty.")
    if not jd_text:
        warnings.append("JD text extraction returned empty.")

    return AnalyzeResponse(candidate=candidate, jd=jd_profile, warnings=warnings)


@app.post("/upload")
async def upload_files(
    cv: UploadFile = File(...),
    jd: UploadFile = File(...)
):
    cv_text = ""
    jd_text = ""

    if cv.filename.endswith(".pdf"):
        cv_text = extract_text_from_pdf(await cv.read())
    elif cv.filename.endswith(".docx"):
        cv_text = extract_text_from_docx(await cv.read())

    if jd.filename.endswith(".pdf"):
        jd_text = extract_text_from_pdf(await jd.read())
    elif jd.filename.endswith(".docx"):
        jd_text = extract_text_from_docx(await jd.read())

    return {
        "cv_preview": cv_text[:1500],
        "jd_preview": jd_text[:1500]
    }
'''

Path('c:\\Users\\msing\\resume-screening-agent\\backend\\main.py').write_text(content, encoding='utf-8')
print("main.py rewritten successfully")
