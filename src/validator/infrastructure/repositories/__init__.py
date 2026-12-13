"""Фабрика хранилища: драйвер и SQLAlchemy импортируются только когда база действительно нужна."""


def make_repository(settings):
    from sqlalchemy import create_engine

    from validator.infrastructure.repositories.sql import SqlRepository
    return SqlRepository(create_engine(settings.database_url, pool_pre_ping=True))
