import tracemalloc
from collections.abc import Iterator
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests import files
from tests.accounts import register
from tests.conftest import FakeClock
from tests.materials import detail, paste, texts, upload

MB = 1024 * 1024


@pytest.fixture(autouse=True)
def session(client: TestClient) -> None:
    assert register(client).status_code == 201


def assert_rejected(client: TestClient, database: Engine, name: str, content: bytes) -> str:
    """The file creates nothing; returns the error code."""
    response = upload(client, name, content)
    assert response.status_code >= 400
    assert set(response.json()) == {"code", "message"}
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM materials")) == 0
    code: str = response.json()["code"]
    expected_status = {"INVALID_FILE": 400, "FILE_TOO_LARGE": 413, "NO_TEXT": 422}
    assert response.status_code == expected_status[code]
    return code


# What is created


def test_pdf_has_a_section_per_page_with_its_number(client: TestClient) -> None:
    created = upload(client, "Biology.pdf", files.pdf("The cell", "", "The nucleus"))

    assert created.status_code == 201
    body = detail(client, created)
    assert (body["title"], body["source"]) == ("Biology", "pdf")
    # The page without text gives no section, and the ones after it keep their number.
    assert [(s["position"], s["page"], s["text"]) for s in body["sections"]] == [
        (0, 1, "The cell"),
        (1, 3, "The nucleus"),
    ]


def test_pdf_that_only_restricts_editing_is_read(client: TestClient) -> None:
    created = upload(client, "a.pdf", files.encrypted_pdf("Open text", user_password=""))

    assert texts(client, created) == ["Open text"]


def test_docx_is_split_at_its_headings(client: TestClient) -> None:
    content = files.word("Intro", "# Cells", "They live.", "They split.", "# Atoms", "They bond.")

    created = upload(client, "Science.docx", content)

    body = detail(client, created)
    assert (body["title"], body["source"]) == ("Science", "docx")
    assert [(s["page"], s["text"]) for s in body["sections"]] == [
        (None, "Intro"),
        (None, "Cells\n\nThey live.\n\nThey split."),
        (None, "Atoms\n\nThey bond."),
    ]


def test_docx_tables_are_read_in_their_place(client: TestClient) -> None:
    content = files.word("Before", [["Organ", "Role"], ["Heart", "Pumps"]], "After")

    assert texts(client, upload(client, "a.docx", content)) == [
        "Before\n\nOrgan | Role\nHeart | Pumps\n\nAfter"
    ]


def test_long_docx_section_is_split_between_paragraphs(client: TestClient) -> None:
    first, second, third = "a" * 1400, "b" * 1400, "c" * 1400

    created = upload(client, "a.docx", files.word("# Long", first, second, third))

    assert texts(client, created) == [f"Long\n\n{first}\n\n{second}", third]


def test_txt_groups_paragraphs_without_splitting_them(client: TestClient) -> None:
    first, second, huge = "a" * 1400, "b\n" * 700 + "b", "c" * 5000
    content = f"{first}\r\n\r\n{second}\n \n{huge}\n\nend".encode()

    created = upload(client, "notes.TXT", content)

    body = detail(client, created)
    assert (body["title"], body["source"]) == ("notes", "txt")
    assert [s["text"] for s in body["sections"]] == [f"{first}\n\n{second}", huge, "end"]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "cp1252"])
def test_txt_accepts_the_usual_encodings(client: TestClient, encoding: str) -> None:
    created = upload(client, "a.txt", "La célula “viva”".encode(encoding))

    assert texts(client, created) == ["La célula “viva”"]


def test_pasted_text_creates_a_material(client: TestClient, clock: FakeClock) -> None:
    created = paste(client, "First.\n\nSecond.", title="  My notes ")

    assert created.status_code == 201
    body = created.json()
    assert set(body) == {"id", "title", "source", "chars", "truncated", "created_at"}
    assert (body["title"], body["source"]) == ("My notes", "paste")
    assert (body["chars"], body["truncated"]) == (len("First.\n\nSecond."), False)
    assert datetime.fromisoformat(body["created_at"]) == clock.now
    assert texts(client, created) == ["First.\n\nSecond."]


def test_text_without_blank_lines_takes_each_line_as_a_paragraph(client: TestClient) -> None:
    first, second, third = "a" * 1400, "b" * 1400, "c" * 1400

    created = paste(client, f"{first}\n{second}\n{third}")

    assert texts(client, created) == [f"{first}\n\n{second}", third]


def test_characters_the_database_cannot_store_are_removed(client: TestClient) -> None:
    created = paste(client, "one\x00 two\x07")

    assert texts(client, created) == ["one two"]


# Limits


def test_text_over_100_000_characters_is_cut(client: TestClient) -> None:
    created = paste(client, "a" * 60_000 + "\n\n" + "b" * 60_000)

    assert (created.json()["chars"], created.json()["truncated"]) == (100_000, True)
    assert texts(client, created) == ["a" * 60_000, "b" * 40_000]


def test_text_of_exactly_100_000_characters_is_complete(client: TestClient) -> None:
    created = paste(client, "a" * 100_000)

    assert (created.json()["chars"], created.json()["truncated"]) == (100_000, False)


def test_file_of_4_mb_is_accepted(client: TestClient) -> None:
    assert upload(client, "a.txt", b"a" * (4 * MB)).status_code == 201


def test_file_over_4_mb_is_413(client: TestClient, database: Engine) -> None:
    assert assert_rejected(client, database, "a.txt", b"a" * (4 * MB + 1)) == "FILE_TOO_LARGE"


def test_body_without_a_declared_length_is_also_limited(client: TestClient) -> None:
    sent = 0

    def endless() -> Iterator[bytes]:
        nonlocal sent
        yield b'{"title": "a", "text": "'
        while sent < 20 * MB:
            sent += MB
            yield b"a" * MB

    response = client.post(
        "/materials", content=endless(), headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 413
    assert response.json()["code"] == "FILE_TOO_LARGE"


def test_docx_that_expands_over_50_mb_is_rejected_without_expanding_it(
    client: TestClient, database: Engine
) -> None:
    content = files.oversized_word(50 * MB)
    assert len(content) < MB

    tracemalloc.start()
    code = assert_rejected(client, database, "bomb.docx", content)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert code == "INVALID_FILE"
    assert peak < 10 * MB


# Files that are not what they say


@pytest.mark.parametrize(
    ("name", "content"),
    [
        pytest.param("program.pdf", files.EXECUTABLE, id="executable as pdf"),
        pytest.param("program.txt", files.EXECUTABLE, id="executable as txt"),
        pytest.param("a.docx", files.archive({"a.txt": b"hello"}), id="any zip as docx"),
        pytest.param("a.docx", files.archive({})[:10], id="broken zip as docx"),
        pytest.param("a.docx", files.pdf("Hello"), id="pdf as docx"),
        pytest.param("a.txt", files.pdf("Hello"), id="pdf as txt"),
        pytest.param("a.pdf", files.word("Hello"), id="docx as pdf"),
        pytest.param("a.pdf", b"%PDF-1.7\nnothing else", id="broken pdf"),
        pytest.param("a.md", b"hello", id="unknown extension"),
        pytest.param("a", b"hello", id="no extension"),
    ],
)
def test_wrong_content_is_invalid_file(
    client: TestClient, database: Engine, name: str, content: bytes
) -> None:
    assert assert_rejected(client, database, name, content) == "INVALID_FILE"


@pytest.mark.parametrize(
    ("name", "content"),
    [
        pytest.param("a.pdf", files.pdf("", ""), id="scanned pdf"),
        pytest.param("a.pdf", files.encrypted_pdf("Secret", "1234"), id="pdf with password"),
        pytest.param("a.docx", files.ENCRYPTED_WORD, id="docx with password"),
        pytest.param("a.docx", files.word(), id="docx without text"),
        pytest.param("a.txt", b" \n\n ", id="blank txt"),
        pytest.param("a.pdf", b"", id="empty file"),
    ],
)
def test_file_without_readable_text_is_no_text(
    client: TestClient, database: Engine, name: str, content: bytes
) -> None:
    assert assert_rejected(client, database, name, content) == "NO_TEXT"


def test_blank_pasted_text_is_no_text(client: TestClient) -> None:
    response = paste(client, " \n ")

    assert response.status_code == 422
    assert response.json()["code"] == "NO_TEXT"


# Malformed requests


@pytest.mark.parametrize(
    "request_args",
    [
        pytest.param({"json": {"text": "Hello"}}, id="no title"),
        pytest.param({"json": {"title": "  ", "text": "Hello"}}, id="blank title"),
        pytest.param({"json": {"title": "a" * 201, "text": "Hello"}}, id="long title"),
        pytest.param({"json": {"title": "a\x00", "text": "Hello"}}, id="null in the title"),
        pytest.param({"json": {"title": "a"}}, id="no text"),
        pytest.param(
            {"content": b"{", "headers": {"Content-Type": "application/json"}}, id="broken json"
        ),
        pytest.param({"files": {"other": ("a.txt", b"Hello")}}, id="no file"),
        pytest.param(
            {"content": b"x", "headers": {"Content-Type": "multipart/form-data"}},
            id="broken form",
        ),
        pytest.param({"data": {"file": "Hello"}}, id="another content type"),
        pytest.param({}, id="no body"),
    ],
)
def test_malformed_request_is_invalid_input(
    client: TestClient, request_args: dict[str, object]
) -> None:
    response = client.request("POST", "/materials", **request_args)  # type: ignore[arg-type]

    assert response.status_code == 422
    assert set(response.json()) == {"code", "message"}
    assert response.json()["code"] == "INVALID_INPUT"


def test_long_file_name_is_cut_to_fit_the_title(client: TestClient) -> None:
    created = upload(client, "a" * 240 + ".txt", b"Hello")

    assert created.json()["title"] == "a" * 200
