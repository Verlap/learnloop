from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

_PLAIN_SCHEME = "postgresql://"
_DRIVER_SCHEME = "postgresql+psycopg://"


def sqlalchemy_url(url: str) -> str:
    """Use the psycopg 3 driver for plain postgresql:// URLs, such as the ones Neon gives."""
    if url.startswith(_PLAIN_SCHEME):
        return _DRIVER_SCHEME + url.removeprefix(_PLAIN_SCHEME)
    return url


def create_db_engine(url: str) -> Engine:
    return create_engine(
        sqlalchemy_url(url),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


def get_db(request: Request) -> Iterator[Session]:
    """A database session per request. Nothing is saved unless the endpoint commits."""
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        yield session


Db = Annotated[Session, Depends(get_db)]
