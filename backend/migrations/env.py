from alembic import context

from awards import (
    models_access,
    models_auth,
    models_bonus,
    models_event,
    models_jobs,
    models_login,
    models_suggestions,
    models_telegram,
)
from awards.database import Base, engine

metadata = Base.metadata
registered_tables = (
    models_login.TelegramLoginCode,
    models_auth.User,
    models_bonus.BonusVideo,
    models_access.TelegramAccess,
    models_telegram.TelegramContact,
    models_event.Season,
    models_jobs.IconJob,
    models_suggestions.NominationSuggestion,
)


def run() -> None:
    if context.is_offline_mode():
        context.configure(url=str(engine.url), target_metadata=metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


run()
