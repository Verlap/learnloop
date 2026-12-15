"""La migración inicial crea las cinco tablas del modelo y se puede revertir."""

from alembic import command
from sqlalchemy import Connection, inspect
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import alembic_config

TABLES = {"users", "courses", "lessons", "enrollments", "lesson_progress"}


def _migrate(connection: Connection, action: str, target: str) -> None:
    config = alembic_config()
    config.attributes["connection"] = connection
    if action == "upgrade":
        command.upgrade(config, target)
    else:
        command.downgrade(config, target)


def _table_names(connection: Connection) -> set[str]:
    return set(inspect(connection).get_table_names())


async def test_upgrade_y_downgrade_de_la_migracion(db_session: AsyncSession) -> None:
    # Todo ocurre dentro de la transacción de la prueba, que se revierte al final.
    connection = await db_session.connection()

    assert TABLES <= await connection.run_sync(_table_names)

    await connection.run_sync(_migrate, "downgrade", "base")
    assert not TABLES & await connection.run_sync(_table_names)

    await connection.run_sync(_migrate, "upgrade", "head")
    assert TABLES <= await connection.run_sync(_table_names)
