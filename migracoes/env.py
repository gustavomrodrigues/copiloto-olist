from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

from copiloto_olist.config import Config
from copiloto_olist.tabelas import Base

fileConfig(context.config.config_file_name)

engine = create_engine(Config().database_url.get_secret_value())

with engine.connect() as conexao:
    context.configure(connection=conexao, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
