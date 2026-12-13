"""Тесты с настоящей базой: RUN_DB_TESTS=1 и применённые миграции (alembic upgrade head)."""
import os
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from validator.application.ports import PatientRecord
from validator.domain.models import Issue, Level
from validator.infrastructure.repositories.sql import SqlRepository
from validator.settings import Settings

pytestmark = pytest.mark.skipif(not os.getenv("RUN_DB_TESTS"), reason="нужна база: RUN_DB_TESTS=1")

INSERT_MESSAGE = "INSERT INTO message (source, fmt, status) VALUES ('t', 'hl7', 'rejected') RETURNING id"
INSERT_ERROR = ("INSERT INTO validation_error (message_pk, rule_code, level, path, message) "
                "VALUES (:m, :code, 'error', 'X', 'm')")


@pytest.fixture
def engine():
    eng = create_engine(Settings.from_env().database_url)
    yield eng
    eng.dispose()


def test_rules_are_seeded(engine):
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM validation_rule")).scalar() == 37
        assert conn.execute(text("SELECT level FROM validation_rule WHERE code = 'WRN-001'")).scalar() == "warning"


def test_foreign_key_rejects_unknown_rule(engine):
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            pk = conn.execute(text(INSERT_MESSAGE)).scalar()
            conn.execute(text(INSERT_ERROR), {"m": pk, "code": "NO-SUCH"})


def test_deleting_message_deletes_its_issues(engine):
    with engine.begin() as conn:
        pk = conn.execute(text(INSERT_MESSAGE)).scalar()
        conn.execute(text(INSERT_ERROR), {"m": pk, "code": "REQ-001"})
        conn.execute(text("DELETE FROM message WHERE id = :m"), {"m": pk})
        left = conn.execute(text("SELECT COUNT(*) FROM validation_error WHERE message_pk = :m"), {"m": pk}).scalar()
    assert left == 0


def test_repository_round_trip(engine):
    repo = SqlRepository(engine)
    control_id = "IT-%s" % datetime.now(timezone.utc).timestamp()
    pk = repo.save_message("it", "hl7", control_id, "accepted_with_warnings",
                           [Issue("WRN-001", Level.WARNING, "OBR", "нет OBR", "пояснение")])
    assert repo.is_accepted(control_id) and not repo.is_accepted("IT-NO-SUCH")
    message, issues = repo.get_message(pk)
    assert (message.status, issues[0].rule_code, issues[0].level) == ("accepted_with_warnings", "WRN-001", "warning")
    now = datetime.now(timezone.utc)
    assert pk in {m.id for m in repo.messages_between(now - timedelta(hours=1), now + timedelta(hours=1))}
    assert pk in {i.message_pk for i in repo.issues_between(now - timedelta(hours=1), now + timedelta(hours=1))}
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM message WHERE id = :m"), {"m": pk})


def test_patient_directory_replace(engine):
    repo = SqlRepository(engine)
    assert repo.replace_patients([PatientRecord("P001", "Иванов"), PatientRecord("P002")]) == 2
    assert repo.has_patients() and repo.has_patient("P001") and not repo.has_patient("P999")
    repo.replace_patients([])
    assert not repo.has_patients()
