import os

from alembic import context

from app.db import create_db_engine
from app.models import Base


def run_migrations() -> None:
    # Tests pass the address as an attribute; everything else uses the environment.
    url = context.config.attributes.get("database_url") or os.environ["DATABASE_URL"]
    engine = create_db_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
