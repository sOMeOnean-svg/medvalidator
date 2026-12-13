"""Проверка описания схемы без подключения к базе."""
from validator.infrastructure.db.models import Base

TABLES = {"validation_rule", "message", "validation_error", "patient_directory"}


def test_expected_tables():
    assert set(Base.metadata.tables) == TABLES


def test_every_table_has_primary_key():
    for table in Base.metadata.tables.values():
        assert list(table.primary_key.columns), table.name


def test_error_table_is_linked_to_message_and_rule():
    table = Base.metadata.tables["validation_error"]
    assert {fk.column.table.name for fk in table.foreign_keys} == {"message", "validation_rule"}


def test_error_table_keeps_reason():
    columns = set(Base.metadata.tables["validation_error"].columns.keys())
    assert {"rule_code", "level", "path", "message", "explanation"} <= columns
