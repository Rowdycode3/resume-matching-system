"""
Text Extraction Module
Handles PDF, DOCX, and TXT file parsing to extract raw text.
"""

import os
import logging

logger = logging.getLogger(__name__)


def extract_text_from_file(file_path: str) -> str:
    """
    Extract raw text from a given file.
    Supports: .pdf, .docx, .txt
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.pdf':
        return _extract_from_pdf(file_path)
    elif ext == '.docx':
        return _extract_from_docx(file_path)
    elif ext == '.txt':
        return _extract_from_txt(file_path)
    else:
        raise ValueError(f'Unsupported file type: {ext}')


def _extract_from_pdf(path: str) -> str:
    """Extract text from PDF using PyPDF2."""
    try:
        import PyPDF2
        text_parts = []
        with open(path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return '\n'.join(text_parts)
    except ImportError:
        logger.warning('PyPDF2 not available; trying pdfminer.')
        return _extract_pdf_fallback(path)
    except Exception as e:
        logger.error(f'PDF extraction error: {e}')
        return ''


def _extract_pdf_fallback(path: str) -> str:
    """Fallback PDF extraction using pdfminer.six."""
    try:
        from pdfminer.high_level import extract_text
        return extract_text(path)
    except Exception as e:
        logger.error(f'PDF fallback extraction error: {e}')
        return ''


def _extract_from_docx(path: str) -> str:
    """Extract text from DOCX using python-docx."""
    try:
        from docx import Document
        doc = Document(path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

        # Also extract text from tables
        table_texts = []
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        table_texts.append(cell.text.strip())

        return '\n'.join(paragraphs + table_texts)
    except Exception as e:
        logger.error(f'DOCX extraction error: {e}')
        return ''


def _extract_from_txt(path: str) -> str:
    """Extract text from plain text files."""
    try:
        encodings = ['utf-8', 'latin-1', 'cp1252']
        for enc in encodings:
            try:
                with open(path, 'r', encoding=enc) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        return ''
    except Exception as e:
        logger.error(f'TXT extraction error: {e}')
        return ''
