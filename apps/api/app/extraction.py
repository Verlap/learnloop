"""Turns a file or a text into the sections of a material."""

import logging
import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePath
from typing import Literal
from zipfile import ZipFile

import docx
from docx.table import Table
from pypdf import PasswordType, PdfReader

from app.errors import ApiError

logger = logging.getLogger(__name__)

Source = Literal["pdf", "docx", "txt", "paste"]

MAX_CHARS = 100_000
SECTION_CHARS = 3_000
MAX_EXPANDED_BYTES = 50 * 1024 * 1024

_OLE_SIGNATURE = bytes.fromhex("d0cf11e0a1b11ae1")
_ENCRYPTED_PACKAGE = "EncryptedPackage".encode("utf-16-le")
# Control characters (except tab and line breaks) and lone surrogates: PostgreSQL rejects some of
# them, and none is text.
_NOT_TEXT = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]")
_BLANK_LINE = re.compile(r"\n[^\S\n]*\n")


@dataclass(frozen=True)
class ExtractedSection:
    text: str
    page: int | None = None


@dataclass(frozen=True)
class Extracted:
    source: Source
    sections: list[ExtractedSection]
    truncated: bool

    @property
    def chars(self) -> int:
        return sum(len(section.text) for section in self.sections)


def _invalid_file() -> ApiError:
    return ApiError(400, "INVALID_FILE", "The file is not a valid PDF, DOCX or TXT.")


def _no_text() -> ApiError:
    return ApiError(422, "NO_TEXT", "There is no readable text.")


def clean(text: str) -> str:
    return _NOT_TEXT.sub("", text.replace("\r\n", "\n").replace("\r", "\n")).strip()


def extract_file(name: str, data: bytes) -> Extracted:
    reader = _READERS.get(PurePath(name).suffix.lower())
    if reader is None:
        raise _invalid_file()
    if not data:
        raise _no_text()
    source, read = reader
    try:
        return _collect(source, read(data))
    except ApiError:
        raise
    except Exception as exc:
        # The parsers raise all sorts of errors when a file is broken.
        logger.warning("Could not read a %s file: %r", source, exc)
        raise _invalid_file() from exc


def extract_paste(text: str) -> Extracted:
    return _collect("paste", _group(_paragraphs(text)))


def _collect(source: Source, sections: Iterable[ExtractedSection]) -> Extracted:
    """Keep sections up to the limit. Whatever comes after it is never read."""
    kept: list[ExtractedSection] = []
    available = MAX_CHARS
    truncated = False
    for section in sections:
        text = clean(section.text)
        if not text:
            continue
        if len(text) > available:
            truncated = True
            text = text[:available]
        if text:
            kept.append(ExtractedSection(text, section.page))
        if truncated:
            break
        available -= len(text)
    if not kept:
        raise _no_text()
    return Extracted(source, kept, truncated)


def _paragraphs(text: str) -> list[str]:
    """Split at blank lines or, in a text that has none, at every line."""
    text = clean(text)
    paragraphs = _BLANK_LINE.split(text)
    return paragraphs if len(paragraphs) > 1 else text.split("\n")


def _group(paragraphs: Iterable[str]) -> Iterator[ExtractedSection]:
    """Join paragraphs into sections of about SECTION_CHARS, never splitting one."""
    current: list[str] = []
    size = 0
    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if current and size + len(paragraph) > SECTION_CHARS:
            yield ExtractedSection("\n\n".join(current))
            current, size = [], 0
        current.append(paragraph)
        size += len(paragraph)
    if current:
        yield ExtractedSection("\n\n".join(current))


def _without_page_number(text: str, page: int) -> str:
    """Take out the number printed at the top or the bottom, which the section already has."""
    space = r"[^\S\n]*"
    label = rf"(?:(?:p[áa]gina|p[áa]g|page|p)\b\.?)?{space}"
    total = rf"(?:{space}(?:/|de|of){space}\d+)?"
    number = rf"[^\w\n]*{label}{page}{total}[^\w\n]*"
    text = re.sub(rf"\A{number}(?:\n|\Z)", "", clean(text), flags=re.IGNORECASE)
    return re.sub(rf"(?:\n|\A){number}\Z", "", text, flags=re.IGNORECASE)


def _read_pdf(data: bytes) -> Iterator[ExtractedSection]:
    if b"%PDF-" not in data[:1024]:
        raise _invalid_file()
    reader = PdfReader(BytesIO(data))
    # A PDF that only restricts printing or editing opens with an empty password.
    if reader.is_encrypted and reader.decrypt("") == PasswordType.NOT_DECRYPTED:
        raise _no_text()
    for number, page in enumerate(reader.pages, start=1):
        yield ExtractedSection(_without_page_number(page.extract_text(), number), number)


def _read_docx(data: bytes) -> Iterator[ExtractedSection]:
    if data.startswith(_OLE_SIGNATURE) and _ENCRYPTED_PACKAGE in data:
        raise _no_text()  # a DOCX with a password
    with ZipFile(BytesIO(data)) as archive:
        # zipfile never reads past the size declared here, so a false one does not help.
        if sum(entry.file_size for entry in archive.infolist()) > MAX_EXPANDED_BYTES:
            raise _invalid_file()

    chapter: list[str] = []
    for block in docx.Document(BytesIO(data)).iter_inner_content():
        if isinstance(block, Table):
            chapter.append(_table_text(block))
            continue
        style = block.style.name if block.style else None
        if style and style.startswith("Heading"):
            yield from _group(chapter)
            chapter = []
        chapter.append(block.text)
    yield from _group(chapter)


def _table_text(table: Table) -> str:
    rows = []
    for row in table.rows:
        # A merged cell appears once per column it covers.
        cells = dict.fromkeys(cell._tc for cell in row.cells)
        texts = {cell._tc: cell.text.strip() for cell in row.cells}
        rows.append(" | ".join(texts[cell] for cell in cells))
    return "\n".join(rows)


def _read_txt(data: bytes) -> Iterator[ExtractedSection]:
    if data.startswith((b"%PDF-", b"PK\x03\x04", _OLE_SIGNATURE)):
        raise _invalid_file()
    text = _decode(data)
    if "\x00" in text:
        raise _invalid_file()  # a binary file
    return _group(_paragraphs(text))


def _decode(data: bytes) -> str:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")  # what older Windows programs save


_READERS: dict[str, tuple[Source, Callable[[bytes], Iterator[ExtractedSection]]]] = {
    ".pdf": ("pdf", _read_pdf),
    ".docx": ("docx", _read_docx),
    ".txt": ("txt", _read_txt),
}
