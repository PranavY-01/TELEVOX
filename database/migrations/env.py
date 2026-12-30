from alembic import context
from televox.db import engine

with engine("migrator").connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
