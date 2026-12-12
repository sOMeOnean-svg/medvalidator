"""Тесты с настоящей базой. Запускаются только при RUN_DB_TESTS=1 и применённой миграции (alembic upgrade head)."""
import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from validator.settings import Settings

pytestmark = pytest.mark.skipif(not os.getenv("RUN_DB_TESTS"), reason="нужна база: RUN_DB_TESTS=1")

INSERT_RUN = "INSERT INTO validation_run (file_name) VALUES ('t.xlsx') RETURNING id"
INSERT_ERROR = ("INSERT INTO validation_error (run_id, rule_code, sheet, row_num, column_name, message) "
                "VALUES (:r, :code, 'Пациент', 2, 'x', 'm')")


@pytest.fixture
def engine():
    eng = create_engine(Settings.from_env().database_url)
    yield eng
    eng.dispose()


def test_seed_data_loaded(engine):
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM validation_rule")).scalar() >= 23
        assert conn.execute(text("SELECT COUNT(*) FROM observation_ref")).scalar() >= 5


def test_foreign_key_rejects_unknown_rule(engine):
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            run_id = conn.execute(text(INSERT_RUN)).scalar()
            conn.execute(text(INSERT_ERROR), {"r": run_id, "code": "NO-SUCH"})


def test_deleting_run_deletes_its_errors(engine):
    with engine.begin() as conn:
        run_id = conn.execute(text(INSERT_RUN)).scalar()
        conn.execute(text(INSERT_ERROR), {"r": run_id, "code": "REQ-001"})
        conn.execute(text("DELETE FROM validation_run WHERE id = :r"), {"r": run_id})
        left = conn.execute(text("SELECT COUNT(*) FROM validation_error WHERE run_id = :r"), {"r": run_id}).scalar()
    assert left == 0
