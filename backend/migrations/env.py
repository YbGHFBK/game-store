from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.db.base import Base
from app.modules.catalog.models import (  # noqa: F401
  product,
  reference,
  review,  # noqa: F401
  wishlist,  # noqa: F401
)
from app.modules.commerce.models import (
  cart,  # noqa: F401
  order,  # noqa: F401
  payment,  # noqa: F401
)
from app.modules.distribution.models import (
  download_log,  # noqa: F401
  library,  # noqa: F401
  product_file,  # noqa: F401
)
from app.modules.identity.models import refresh_token, user  # noqa: F401
from app.modules.projects.models import audit_log, invitation, membership  # noqa: F401

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

database_url = get_settings().database_url.get_secret_value()
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
  fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

MANAGED_SCHEMAS = {
  "identity",
  "catalog",
  "projects",
  "commerce",
  "distribution",
}


def include_name(name, type_, parent_names):
  if type_ == "schema":
    return name in MANAGED_SCHEMAS
  return True


# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
  """Run migrations in 'offline' mode.

  This configures the context with just a URL
  and not an Engine, though an Engine is acceptable
  here as well.  By skipping the Engine creation
  we don't even need a DBAPI to be available.

  Calls to context.execute() here emit the given string to the
  script output.

  """
  url = config.get_main_option("sqlalchemy.url")
  context.configure(
    url=url,
    target_metadata=target_metadata,
    include_schemas=True,
    include_name=include_name,
    literal_binds=True,
    dialect_opts={"paramstyle": "named"},
  )

  with context.begin_transaction():
    context.run_migrations()


def run_migrations_online() -> None:
  """Run migrations in 'online' mode.

  In this scenario we need to create an Engine
  and associate a connection with the context.Preferences: Open User Settings (JSON)

  """

  connectable = engine_from_config(
    config.get_section(config.config_ini_section, {}),
    prefix="sqlalchemy.",
    poolclass=pool.NullPool,
  )

  with connectable.connect() as connection:
    context.configure(
      connection=connection,
      target_metadata=target_metadata,
      include_schemas=True,
      include_name=include_name,
    )

    with context.begin_transaction():
      context.run_migrations()


if context.is_offline_mode():
  run_migrations_offline()
else:
  run_migrations_online()
