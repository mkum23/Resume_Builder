from docx import Document
import io
from typing import Optional


def extract_text_from_docx(file_bytes: bytes) -> str:
    document = Document(io.BytesIO(file_bytes))
    text = []
    for para in document.paragraphs:
        text.append(para.text)
    return clean_text(" ".join(text))


def extract_docx_metadata(file_bytes: bytes) -> dict:
    """Extract metadata from DOCX including author and last modified info"""
    metadata = {
        "author": None,
        "last_modified_by": None,
        "created": None,
        "modified": None,
        "subject": None,
        "title": None
    }
    
    try:
        document = Document(io.BytesIO(file_bytes))
        if document.core_properties:
            props = document.core_properties
            metadata["author"] = props.author
            metadata["last_modified_by"] = props.last_modified_by
            metadata["created"] = props.created
            metadata["modified"] = props.modified
            metadata["subject"] = props.subject
            metadata["title"] = props.title
    except Exception as e:
        print(f"Error extracting DOCX metadata: {e}")
    
    return metadata


def get_docx_last_author(file_bytes: bytes) -> Optional[str]:
    """Extract last author from DOCX - tries last_modified_by first, then author"""
    try:
        metadata = extract_docx_metadata(file_bytes)
        # Try last_modified_by first (who last updated), then author (who created)
        last_author = metadata.get("last_modified_by") or metadata.get("author")
        return last_author if last_author and last_author.strip() else None
    except Exception as e:
        print(f"Error getting DOCX last author: {e}")
        return None


def clean_text(text: str) -> str:
    return " ".join(text.split())
