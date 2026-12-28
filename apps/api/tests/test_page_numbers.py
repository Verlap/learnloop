"""The number printed on each page of a PDF is not part of its text: the section already has it."""

import pytest

from app.errors import ApiError
from app.extraction import extract_file
from tests.files import pdf


def texts(*pages: str) -> list[tuple[int | None, str]]:
    return [(section.page, section.text) for section in extract_file("a.pdf", pdf(*pages)).sections]


@pytest.mark.parametrize(
    "printed", ["2", "- 2 -", "Página 2", "Pág. 2", "Page 2 of 9", "2 / 9", "2 de 9"]
)
def test_the_printed_number_is_removed_from_the_top_and_the_bottom(printed: str) -> None:
    assert texts("One", f"{printed}\nThe cell") == [(1, "One"), (2, "The cell")]
    assert texts("One", f"The cell\n{printed}") == [(1, "One"), (2, "The cell")]


@pytest.mark.parametrize(
    "text",
    [
        "1984\nA novel",  # a number that is not the one of the page
        "2. Organs\nThe heart",  # the title of a part
        "2 cells\nare here",
        "There are\n2\ncells",  # in the middle of the page
    ],
)
def test_other_numbers_stay(text: str) -> None:
    assert texts("One", text)[1] == (2, text)


def test_a_page_with_only_its_number_has_no_text() -> None:
    assert texts("One", "2", "Three") == [(1, "One"), (3, "Three")]
    with pytest.raises(ApiError) as error:
        extract_file("scan.pdf", pdf("1", "2"))
    assert error.value.body.code == "NO_TEXT"
