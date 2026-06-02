# Resume Screening Agent

A lightweight resume screening application with a Streamlit frontend and FastAPI backend. The app extracts candidate profile data from uploaded resumes and compares it against a job description.

## Features

- Upload PDF or DOCX resumes
- Upload job description as a file or paste text
- Perform resume/JD scoring and analysis
- Generates PDF and Excel reports
- Extracts last author metadata from uploaded resumes

## Requirements

- Python 3.11+ (3.13 tested)
- Virtual environment support
- `pip` installed

## Setup

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

If your frontend also requires dependencies, install them in the same virtual environment.

## Run

Start the backend API server:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Start the frontend Streamlit app in a second terminal:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run frontend/app.py --server.port 8501
```

Open the app in your browser at:

- `http://localhost:8501`

## Project structure

- `backend/` - FastAPI backend and parsers
- `frontend/` - Streamlit frontend UI
- `data/` - sample documents and test inputs
- `tests/` - test files (if present)

## Notes

- The frontend currently communicates with the backend at `http://127.0.0.1:8000`
- If you deploy the backend elsewhere, update the API URL in `frontend/app.py`
- Remove any hard-coded paths or secrets before sharing the repo externally

## License

Add an appropriate license before publishing this repository publicly.
