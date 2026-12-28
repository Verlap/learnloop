"""Small files built on the fly for the material tests."""

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import docx
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas


def pdf(*pages: str) -> bytes:
    """A PDF with one page per text. An empty text gives a page with only a drawing."""
    buffer = BytesIO()
    canvas = Canvas(buffer)
    for page in pages:
        if page:
            for line, text in enumerate(page.split("\n")):
                canvas.drawString(72, 720 - 20 * line, text)
        else:
            canvas.rect(72, 72, 200, 200, fill=1)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def encrypted_pdf(text: str, user_password: str) -> bytes:
    writer = PdfWriter(clone_from=PdfReader(BytesIO(pdf(text))))
    writer.encrypt(user_password=user_password, owner_password="owner", algorithm="AES-256")
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def word(*blocks: str | list[list[str]]) -> bytes:
    """A DOCX: "# text" is a heading, other texts are paragraphs and lists are tables."""
    document = docx.Document()
    for block in blocks:
        if isinstance(block, list):
            table = document.add_table(rows=len(block), cols=len(block[0]))
            for row, values in zip(table.rows, block, strict=True):
                for cell, value in zip(row.cells, values, strict=True):
                    cell.text = value
        elif block.startswith("# "):
            document.add_heading(block.removeprefix("# "), level=1)
        else:
            document.add_paragraph(block)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def archive(files: dict[str, bytes]) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as zip_file:
        for name, content in files.items():
            zip_file.writestr(name, content)
    return buffer.getvalue()


def oversized_word(expanded_bytes: int) -> bytes:
    """A valid DOCX that is small on disk but expands to more than the given size."""
    buffer = BytesIO(word("Hello"))
    with ZipFile(buffer, "a", ZIP_DEFLATED) as zip_file:
        zip_file.writestr("word/media/image1.bmp", b"\0" * expanded_bytes)
    return buffer.getvalue()


# How Office stores a DOCX with a password: an OLE container with this stream inside.
ENCRYPTED_WORD = (
    bytes.fromhex("d0cf11e0a1b11ae1") + b"\0" * 504 + "EncryptedPackage".encode("utf-16-le")
)
EXECUTABLE = b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff\x00\x00" + b"\0" * 500
