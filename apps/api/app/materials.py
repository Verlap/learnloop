from dataclasses import dataclass
from datetime import datetime
from pathlib import PurePath
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    StringConstraints,
    ValidationError,
)
from sqlalchemy import select
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException

from app.body_limit import MAX_FILE_BYTES, too_large
from app.db import Db
from app.errors import INVALID_INPUT_RESPONSE, ApiError, ErrorResponse
from app.extraction import Source, clean, extract_file, extract_paste
from app.generation_schemas import GenerationResponse, TextWithCitations
from app.generation_worker import fail_lost
from app.models import Material, Section
from app.session import CurrentUser, get_current_user
from app.validation import without_null

router = APIRouter(
    prefix="/materials",
    tags=["materials"],
    responses={401: {"model": ErrorResponse, "description": "No session, or it has expired"}},
)

MAX_TITLE = 200

NOT_FOUND_RESPONSE: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "It does not exist or belongs to someone else"}
}


class PasteRequest(BaseModel):
    title: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TITLE),
        AfterValidator(without_null),
    ]
    text: str


class MaterialResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    source: Source
    chars: int
    truncated: bool
    created_at: datetime


class SectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    position: int
    page: int | None
    text: str


def _titles(points: list[dict[str, Any]]) -> list[str]:
    return [point["title"] for point in points]


class TopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    section_ids: list[UUID]
    points: Annotated[list[str], BeforeValidator(_titles)]


class MaterialDetailResponse(MaterialResponse):
    sections: list[SectionResponse]
    # Unknown until the first generation.
    main_idea: TextWithCitations | None
    topics: list[TopicResponse]
    uncovered_section_ids: list[UUID]
    generations: list[GenerationResponse]


@dataclass(frozen=True)
class FileUpload:
    name: str
    data: bytes


def _invalid(field: str) -> RequestValidationError:
    return RequestValidationError([{"loc": ("body", field), "type": "invalid"}])


# It depends on the session so that nobody can make the API read a file without one.
async def _read_input(
    request: Request, _user: Annotated[object, Depends(get_current_user)]
) -> FileUpload | PasteRequest:
    """One endpoint takes both a form with a file and JSON, which FastAPI cannot declare."""
    content_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()

    if content_type == "application/json":
        try:
            return PasteRequest.model_validate_json(await request.body())
        except ValidationError as exc:
            errors = [{**error, "loc": ("body", *error["loc"])} for error in exc.errors()]
            raise RequestValidationError(errors) from exc

    if content_type == "multipart/form-data":
        try:
            async with request.form(max_files=1, max_fields=1) as form:
                file = form.get("file")
                if not isinstance(file, UploadFile) or not file.filename:
                    raise _invalid("file")
                return FileUpload(file.filename, await file.read())
        except HTTPException as exc:  # Starlette's answer to a malformed form
            raise _invalid("file") from exc

    raise _invalid("Content-Type")


@router.post(
    "",
    status_code=201,
    response_model=MaterialResponse,
    responses={
        400: {"model": ErrorResponse, "description": "INVALID_FILE"},
        413: {"model": ErrorResponse, "description": "FILE_TOO_LARGE"},
        422: {"model": ErrorResponse, "description": "INVALID_INPUT or NO_TEXT"},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }
                },
                "application/json": {"schema": PasteRequest.model_json_schema()},
            },
        }
    },
)
def create_material(
    request: Request,
    user: CurrentUser,
    source_input: Annotated[FileUpload | PasteRequest, Depends(_read_input)],
    db: Db,
) -> Material:
    if isinstance(source_input, PasteRequest):
        title = source_input.title
        extracted = extract_paste(source_input.text)
    else:
        if len(source_input.data) > MAX_FILE_BYTES:
            raise too_large()
        extracted = extract_file(source_input.name, source_input.data)
        title = clean(PurePath(source_input.name).stem)[:MAX_TITLE] or extracted.source.upper()

    material = Material(
        user_id=user.id,
        title=title,
        source=extracted.source,
        chars=extracted.chars,
        truncated=extracted.truncated,
        created_at=request.app.state.clock(),
        sections=[
            Section(position=position, page=section.page, text=section.text)
            for position, section in enumerate(extracted.sections)
        ],
    )
    db.add(material)
    db.commit()
    return material


@router.get("", response_model=list[MaterialResponse])
def list_materials(user: CurrentUser, db: Db) -> list[Material]:
    query = (
        select(Material)
        .where(Material.user_id == user.id)
        .order_by(Material.created_at.desc(), Material.id)
    )
    return list(db.scalars(query))


def _own_material(material_id: UUID, user: CurrentUser, db: Db) -> Material:
    material = db.get(Material, material_id)
    if material is None or material.user_id != user.id:
        raise ApiError(404, "NOT_FOUND", "The material does not exist.")
    return material


OwnMaterial = Annotated[Material, Depends(_own_material)]


@router.get(
    "/{material_id}",
    response_model=MaterialDetailResponse,
    responses={**INVALID_INPUT_RESPONSE, **NOT_FOUND_RESPONSE},
)
def get_material(request: Request, material: OwnMaterial, db: Db) -> Material:
    fail_lost(db, request.app.state.clock())
    return material


@router.delete(
    "/{material_id}", status_code=204, responses={**INVALID_INPUT_RESPONSE, **NOT_FOUND_RESPONSE}
)
def delete_material(material: OwnMaterial, db: Db) -> None:
    db.delete(material)
    db.commit()
