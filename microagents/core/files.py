"""Safe reading of uploaded files: size limits, type checks, no paths, nothing written to disk."""
import csv
import io
from html import unescape

from .errors import AgentError

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 300


def read_pdf(data: bytes, name: str = "file") -> list[str]:
    """Return the text of each page."""
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    if not data.lstrip()[:5].startswith(b"%PDF"):
        raise AgentError("INVALID_FILE", f"{name} is not a PDF file.")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise AgentError("INVALID_FILE", f"{name} is protected with a password.")
        if len(reader.pages) > MAX_PAGES:
            raise AgentError("FILE_TOO_LARGE", f"{name} has more than {MAX_PAGES} pages.")
        return [unescape(p.extract_text() or "").strip() for p in reader.pages]
    except AgentError:
        raise
    except (PyPdfError, ValueError, KeyError, TypeError, RecursionError, OSError, AttributeError, IndexError):
        raise AgentError("INVALID_FILE", f"{name} could not be read. It may be damaged.") from None


def read_text(data: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise AgentError("INVALID_FILE", "The text file could not be decoded. Save it as UTF-8.")


def read_csv(data: bytes, required: dict[str, tuple[str, ...]], max_rows: int = 5000) -> list[dict]:
    """Read a CSV with , or ; or tab. `required` maps our column name to accepted header names."""
    text = read_text(data)
    if "\x00" in text:
        raise AgentError("INVALID_FILE", "This does not look like a CSV file.")
    first = text.lstrip().split("\n", 1)[0]
    delim = max(",;\t", key=first.count)
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    rows = [(n, r) for n, r in enumerate(rows, 1) if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise AgentError("INVALID_FILE", "The CSV has no data rows.")
    if len(rows) - 1 > max_rows:
        raise AgentError("FILE_TOO_LARGE", f"The CSV has more than {max_rows} rows.")
    head = [h.strip().lower().replace(" ", "_") for h in rows[0][1]]
    index = {}
    for ours, names in required.items():
        hit = [head.index(n) for n in names if n in head]
        if hit:
            index[ours] = hit[0]
    return [{"_row": n, **{k: (r[i].strip() if i < len(r) else "") for k, i in index.items()}} for n, r in rows[1:]]


def need_columns(rows: list[dict], *cols: str) -> None:
    missing = [c for c in cols if c not in rows[0]]
    if missing:
        raise AgentError("INVALID_FILE", f"The CSV is missing these columns: {', '.join(missing)}.")
