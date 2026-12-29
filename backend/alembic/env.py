"""Alembic uses the same settings and models as the application."""

from alembic import context
from app import models  # noqa: F401  (loads every table into Base.metadata)
from app.core.database import Base, engine

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
