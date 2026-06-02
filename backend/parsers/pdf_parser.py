import fitz  # PyMuPDF
import io
from typing import Optional, Tuple

def extract_text_from_pdf(file_bytes: bytes) -> str:
    text = ""
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page in doc:
            text += page.get_text()
    return clean_text(text)

def extract_pdf_metadata(file_bytes: bytes) -> dict:
    """Extract metadata from PDF including author and last modified info"""
    metadata = {
        "author": None,
        "creator": None,
        "producer": None,
        "subject": None,
        "title": None,
        "last_modified": None
    }
    
    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            pdf_meta = doc.metadata
            if pdf_meta:
                metadata["author"] = pdf_meta.get("author")
                metadata["creator"] = pdf_meta.get("creator")
                metadata["producer"] = pdf_meta.get("producer")
                metadata["subject"] = pdf_meta.get("subject")
                metadata["title"] = pdf_meta.get("title")
                metadata["last_modified"] = pdf_meta.get("modDate")
    except Exception as e:
        print(f"Error extracting PDF metadata: {e}")
    
    return metadata

def get_pdf_last_author(file_bytes: bytes) -> Optional[str]:
    """Extract last author from PDF - tries author, creator, and producer fields"""
    try:
        metadata = extract_pdf_metadata(file_bytes)
        # Try author first, then creator, then producer
        last_author = metadata.get("author") or metadata.get("creator") or metadata.get("producer")
        return last_author if last_author and last_author.strip() else None
    except Exception as e:
        print(f"Error getting PDF last author: {e}")
        return None

def clean_text(text: str) -> str:
    return " ".join(text.split())
