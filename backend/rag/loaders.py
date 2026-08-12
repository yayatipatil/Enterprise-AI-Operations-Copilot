import os
import re
import logging
from pathlib import Path
from typing import List, Dict, Any
import fitz  # PyMuPDF
import docx

logger = logging.getLogger(__name__)

def clean_text(text: str) -> str:
    """
    Cleans raw document text by stripping null bytes, normalizing carriage returns, 
    and eliminating excessive whitespace.
    """
    if not text:
        return ""
    # Strip null bytes and non-printable characters
    text = text.replace("\x00", "")
    # Normalize Windows carriage returns
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Replace multiple consecutive vertical newlines (more than 3) with double newline
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def load_pdf(file_path: Path) -> List[Dict[str, Any]]:
    """
    Loads a PDF file and extracts text page by page.
    """
    pages = []
    try:
        doc = fitz.open(str(file_path))
        for page_num, page in enumerate(doc):
            raw_text = page.get_text()
            cleaned = clean_text(raw_text)
            if cleaned:
                pages.append({
                    "text": cleaned,
                    "page": page_num + 1
                })
        doc.close()
    except Exception as e:
        logger.error(f"Error loading PDF file {file_path}: {e}", exc_info=True)
        raise RuntimeError(f"Failed to parse PDF {file_path.name}: {str(e)}")
    return pages

def load_docx(file_path: Path) -> List[Dict[str, Any]]:
    """
    Loads a DOCX file and extracts text.
    DOCX files do not have standard physical pages in python-docx, so we return a single page entity.
    """
    pages = []
    try:
        doc = docx.Document(str(file_path))
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)
        
        # Also extract table text if present
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    full_text.append(" | ".join(row_text))
                    
        text = "\n".join(full_text)
        cleaned = clean_text(text)
        if cleaned:
            pages.append({
                "text": cleaned,
                "page": 1
            })
    except Exception as e:
        logger.error(f"Error loading DOCX file {file_path}: {e}", exc_info=True)
        raise RuntimeError(f"Failed to parse DOCX {file_path.name}: {str(e)}")
    return pages

def load_txt(file_path: Path) -> List[Dict[str, Any]]:
    """
    Loads a plain text file.
    """
    pages = []
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        cleaned = clean_text(text)
        if cleaned:
            pages.append({
                "text": cleaned,
                "page": 1
            })
    except Exception as e:
        logger.error(f"Error loading TXT file {file_path}: {e}", exc_info=True)
        raise RuntimeError(f"Failed to parse TXT {file_path.name}: {str(e)}")
    return pages

def load_markdown(file_path: Path) -> List[Dict[str, Any]]:
    """
    Loads a Markdown file. We treat Markdown text similar to TXT but keep headers.
    """
    return load_txt(file_path)

def load_document(file_path: Path) -> List[Dict[str, Any]]:
    """
    Detects file extension and routes to appropriate loader.
    """
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        return load_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        return load_docx(file_path)
    elif ext in [".txt"]:
        return load_txt(file_path)
    elif ext in [".md", ".markdown"]:
        return load_markdown(file_path)
    else:
        logger.warning(f"Unsupported file format: {ext} for file: {file_path.name}. Reading as plain text.")
        try:
            return load_txt(file_path)
        except Exception:
            raise ValueError(f"Unsupported file format {ext} that could not be parsed.")
