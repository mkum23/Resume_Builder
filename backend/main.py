from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from .parsers.pdf_parser import extract_text_from_pdf, get_pdf_last_author
from .parsers.docx_parser import extract_text_from_docx, get_docx_last_author
from .extractor import extract_candidate_profile, extract_jd_profile
from .scorer import generate_match_analysis
from .match_builder import build_screening_plan
from .models import AnalyzeResponse
from .report_pdf import build_pdf_report
from .report_excel import build_excel_report
from .audit_store import log_event, list_events, init_db
import io
import logging

init_db()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Resume Screening Agent")


def _get_recommendation(overall_score: float) -> str:
    if overall_score >= 80:
        return "Strong Match - Recommend for interview"
    elif overall_score >= 60:
        return "Good Match - Consider for interview"
    elif overall_score >= 40:
        return "Moderate Match - May require additional evaluation"
    return "Weak Match - Not recommended"


async def _get_jd_text(jd_file: UploadFile | None = None, jd_text: str | None = None) -> str:
    if jd_text and jd_text.strip():
        return jd_text
    if jd_file and jd_file.filename:
        return _read_file_text(jd_file, await jd_file.read())
    return ""


@app.get("/health")
def health():
    return {"status": "OK"}


def _read_file_text(file: UploadFile, data: bytes) -> str:
    filename = file.filename.lower() if file.filename else ""
    content_type = file.content_type or ""
    logger.info(f"Reading file: filename={filename}, content_type={content_type}, data_length={len(data)}")

    if filename.endswith(".pdf") or "application/pdf" in content_type or data.startswith(b"%PDF"):
        return extract_text_from_pdf(data)

    if filename.endswith(".docx") or "word" in content_type or data.startswith(b"PK"):
        return extract_text_from_docx(data)

    if not data:
        return ""

    # For other file types (like .txt), try to decode as UTF-8 text with fallbacks.
    try:
        text = data.decode('utf-8')
        logger.info(f"Decoded UTF-8 text length={len(text)}")
        return text
    except UnicodeDecodeError:
        logger.warning("UTF-8 decode failed, falling back to latin-1")

    text = data.decode('latin-1')
    if text.strip():
        logger.info(f"Decoded latin-1 text length={len(text)}")
        return text

    text = data.decode('utf-8', errors='replace')
    logger.info(f"Decoded text with replacement length={len(text)}")
    return text


def _get_file_last_author(file: UploadFile, data: bytes) -> str | None:
    """Extract last author/modifier from a file"""
    filename = file.filename.lower() if file.filename else ""
    content_type = file.content_type or ""
    
    try:
        if filename.endswith(".pdf") or "application/pdf" in content_type or data.startswith(b"%PDF"):
            return get_pdf_last_author(data)

        if filename.endswith(".docx") or "word" in content_type or data.startswith(b"PK"):
            return get_docx_last_author(data)
    except Exception as e:
        logger.warning(f"Error extracting last author: {e}")
    
    return None


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    cv: UploadFile = File(...),
    jd: UploadFile | None = File(None),
    jd_text: str | None = Form(None),
):
    try:
        logger.debug(f"CV filename: {cv.filename}, JD filename: {jd.filename if jd else 'None'}")
        cv_bytes = await cv.read()
        cv_text = _read_file_text(cv, cv_bytes)
        jd_text_value = await _get_jd_text(jd, jd_text)
        logger.debug(f"CV bytes length: {len(cv_bytes)}, JD text length: {len(jd_text_value)}")

        jd_text = jd_text_value

        logger.debug(f"CV text length: {len(cv_text)}, first 50 chars: {cv_text[:50]}")
        logger.debug(f"JD text length: {len(jd_text)}, first 50 chars: {jd_text[:50]}")

        candidate = extract_candidate_profile(cv_text)
        jd_profile = extract_jd_profile(jd_text)

        warnings = []
        if not cv_bytes:
            warnings.append(f"CV upload was empty. Filename: {cv.filename}")
        elif not cv_text.strip():
            warnings.append(f"CV text extraction returned empty after decode. Filename: {cv.filename}, data length: {len(cv_bytes)}")
        if not jd_text.strip():
            warnings.append("JD input was empty. Please provide a JD file or paste JD text.")

        # Generate match analysis
        match_analysis = None
        try:
            if candidate and jd_profile:
                match_analysis = generate_match_analysis(candidate, jd_profile)
                logger.info(f"Match analysis completed successfully with score: {match_analysis.overall_score:.1f}")
            else:
                warnings.append("Could not generate match analysis: candidate or JD profile is empty")
        except Exception as e:
            logger.error(f"Failed to generate match analysis: {e}", exc_info=True)
            warnings.append(f"Failed to generate match analysis. Please check the backend logs.")

        return AnalyzeResponse(candidate=candidate, jd=jd_profile, match_analysis=match_analysis, warnings=warnings)
    except Exception as e:
        logger.error(f"Error in analyze endpoint: {e}", exc_info=True)
        return AnalyzeResponse(candidate=None, jd=None, match_analysis=None, warnings=[f"Error: {str(e)}"])


@app.post("/upload")
async def upload_files(
    cv: UploadFile = File(...),
    jd: UploadFile | None = File(None),
    jd_text: str | None = Form(None),
):
    cv_text = ""
    jd_text_value = ""

    if cv.filename.endswith(".pdf"):
        cv_text = extract_text_from_pdf(await cv.read())
    elif cv.filename.endswith(".docx"):
        cv_text = extract_text_from_docx(await cv.read())
    else:
        cv_text = (await cv.read()).decode('utf-8', errors='replace')

    jd_text_value = await _get_jd_text(jd, jd_text)

    return {
        "cv_preview": cv_text[:1500],
        "jd_preview": jd_text_value[:1500]
    }


@app.post("/score")
async def score(
    cv: UploadFile = File(...),
    jd: UploadFile | None = File(None),
    jd_text: str | None = Form(None),
):
    cv_bytes = await cv.read()
    cv_text = _read_file_text(cv, cv_bytes)
    jd_text = await _get_jd_text(jd, jd_text)
    
    # Extract last author from CV
    cv_last_author = _get_file_last_author(cv, cv_bytes)

    candidate = extract_candidate_profile(cv_text)
    jd_profile = extract_jd_profile(jd_text)

    match_analysis = generate_match_analysis(candidate, jd_profile)
    screening_plan = build_screening_plan(candidate, jd_profile, match_analysis)

    return {
        "candidate": candidate,
        "jd": jd_profile,
        "match_analysis": match_analysis,
        "screening_plan": screening_plan,
        "cv_last_author": cv_last_author
    }


@app.post("/report/pdf")
async def report_pdf(
    cv: UploadFile = File(...),
    jd: UploadFile | None = File(None),
    jd_text: str | None = Form(None),
):
    cv_text = _read_file_text(cv, await cv.read())
    jd_text = await _get_jd_text(jd, jd_text)

    candidate = extract_candidate_profile(cv_text)
    jd_profile = extract_jd_profile(jd_text)
    match_analysis = generate_match_analysis(candidate, jd_profile)
    screening_plan = build_screening_plan(candidate, jd_profile, match_analysis)

    recommendation = _get_recommendation(match_analysis.overall_score)
    log_event(user="poc-user", overall_score=match_analysis.overall_score, recommendation=recommendation)

    pdf_bytes = build_pdf_report(candidate, jd_profile, match_analysis, screening_plan, recommendation)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=screening_report.pdf"}
    )


@app.post("/report/excel")
async def report_excel(
    cv: UploadFile = File(...),
    jd: UploadFile | None = File(None),
    jd_text: str | None = Form(None),
):
    cv_text = _read_file_text(cv, await cv.read())
    jd_text = await _get_jd_text(jd, jd_text)

    candidate = extract_candidate_profile(cv_text)
    jd_profile = extract_jd_profile(jd_text)
    match_analysis = generate_match_analysis(candidate, jd_profile)
    screening_plan = build_screening_plan(candidate, jd_profile, match_analysis)

    recommendation = _get_recommendation(match_analysis.overall_score)
    log_event(user="poc-user", overall_score=match_analysis.overall_score, recommendation=recommendation)

    xlsx_bytes = build_excel_report(candidate, jd_profile, match_analysis, screening_plan, recommendation)
    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=screening_report.xlsx"}
    )


@app.get("/audit/recent")
def audit_recent(limit: int = 20):
    rows = list_events(limit)
    return [
        {"id": r[0], "timestamp": r[1], "user": r[2], "overall_score": r[3], "recommendation": r[4]}
        for r in rows
    ]
