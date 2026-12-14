import os

from alembic import context
from sqlalchemy import create_engine

import config
import models  # noqa: F401  (registers every table on Base.metadata)
from database import Base

target_metadata = Base.metadata


def run_migrations_online() -> None:
    engine = create_engine(os.getenv("ALEMBIC_URL") or config.DATABASE_URL)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
