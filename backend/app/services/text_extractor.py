from __future__ import annotations

import io
import logging

from app.services.file_service import extract_file_extension

logger = logging.getLogger(__name__)

# Minimum number of non-whitespace characters for a PDF to be considered
# as having an embedded text layer. Below this, it is treated as scanned.
_MIN_PDF_TEXT_CHARS = 1

_OCR_REQUIRED_MESSAGE = (
    "PDF has no embedded text layer (scanned document). OCR is required, "
    "which is outside the MVP scope"
)


def extract_text(file_bytes: bytes, filename: str) -> dict:
    """Extract readable text from PDF, DOCX or TXT file content.

    The uploaded bytes are processed purely in memory and are never written
    to disk.

    Returns:
        {
            "success": bool,
            "text": str,
            "format": "PDF" | "DOCX" | "TXT" | "UNKNOWN",
            "error": str | None,
        }

    This function never raises; failures are reported through the
    `success` and `error` keys.
    """
    extension = extract_file_extension(filename)

    if not isinstance(file_bytes, (bytes, bytearray)) or len(file_bytes) == 0:
        return _result(
            False, "", _format_from_extension(extension), "File content is empty"
        )

    file_bytes = bytes(file_bytes)

    try:
        if extension == ".pdf":
            return _extract_pdf(file_bytes)
        if extension == ".docx":
            return _extract_docx(file_bytes)
        if extension == ".txt":
            return _extract_txt(file_bytes)
    except (
        Exception
    ) as exc:  # noqa: BLE001 - extraction must never crash the upload flow
        logger.exception("Unexpected error while extracting text from '%s'", filename)
        return _result(
            False,
            "",
            _format_from_extension(extension),
            f"Text extraction failed: {exc}",
        )

    return _result(
        False,
        "",
        "UNKNOWN",
        f"Unsupported file format '{extension or filename}'",
    )


def _extract_pdf(file_bytes: bytes) -> dict:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return _result(False, "", "PDF", "PyMuPDF is not installed")

    document = None
    try:
        document = fitz.open(stream=file_bytes, filetype="pdf")

        if document.needs_pass:
            return _result(False, "", "PDF", "PDF is password protected")

        pages_text: list[str] = []
        for page in document:
            page_text = page.get_text("text") or ""
            if page_text.strip():
                pages_text.append(page_text.strip())

        text = "\n".join(pages_text).strip()

        if (
            len(text.replace(" ", "").replace("\n", "").replace("\t", ""))
            < _MIN_PDF_TEXT_CHARS
        ):
            return _result(False, "", "PDF", _OCR_REQUIRED_MESSAGE)

        return _result(True, text, "PDF", None)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to parse PDF: %s", exc)
        return _result(False, "", "PDF", f"Failed to read PDF: {exc}")
    finally:
        if document is not None:
            try:
                document.close()
            except Exception:  # noqa: BLE001
                pass


def _extract_docx(file_bytes: bytes) -> dict:
    try:
        from docx import Document
    except ImportError:
        return _result(False, "", "DOCX", "python-docx is not installed")

    try:
        document = Document(io.BytesIO(file_bytes))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to parse DOCX: %s", exc)
        return _result(False, "", "DOCX", f"Failed to read DOCX: {exc}")

    parts: list[str] = []

    try:
        for paragraph in document.paragraphs:
            if paragraph.text and paragraph.text.strip():
                parts.append(paragraph.text.strip())

        for table in document.tables:
            for row in table.rows:
                seen_cells: set[int] = set()
                row_values: list[str] = []
                for cell in row.cells:
                    cell_id = id(cell._tc)  # avoid duplicates from merged cells
                    if cell_id in seen_cells:
                        continue
                    seen_cells.add(cell_id)
                    cell_text = (cell.text or "").strip()
                    if cell_text:
                        row_values.append(cell_text)
                if row_values:
                    parts.append(" | ".join(row_values))

        for section in document.sections:
            for container in (section.header, section.footer):
                for paragraph in container.paragraphs:
                    if paragraph.text and paragraph.text.strip():
                        parts.append(paragraph.text.strip())
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to read DOCX content: %s", exc)
        return _result(False, "", "DOCX", f"Failed to read DOCX content: {exc}")

    text = "\n".join(parts).strip()
    if not text:
        return _result(False, "", "DOCX", "DOCX contains no readable text")

    return _result(True, text, "DOCX", None)


def _extract_txt(file_bytes: bytes) -> dict:
    text = _decode_text(file_bytes)

    if text is None:
        return _result(False, "", "TXT", "Unable to decode text file")

    text = text.replace("\x00", "").strip()
    if not text:
        return _result(False, "", "TXT", "TXT file contains no readable text")

    return _result(True, text, "TXT", None)


def _decode_text(file_bytes: bytes) -> str | None:
    if file_bytes.startswith(b"\xef\xbb\xbf"):
        try:
            return file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            pass

    if file_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return file_bytes.decode("utf-16")
        except UnicodeDecodeError:
            pass

    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue

    return None


def _format_from_extension(extension: str) -> str:
    return {
        ".pdf": "PDF",
        ".docx": "DOCX",
        ".txt": "TXT",
    }.get(extension, "UNKNOWN")


def _result(success: bool, text: str, file_format: str, error: str | None) -> dict:
    return {
        "success": success,
        "text": text,
        "format": file_format,
        "error": error,
    }
