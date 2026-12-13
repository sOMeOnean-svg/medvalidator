"""Хранилище в PostgreSQL (SQLAlchemy). Любая ошибка базы превращается в StorageError с понятным текстом."""
from functools import wraps

from sqlalchemy import delete, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from validator.application.ports import StorageError, StoredIssue, StoredMessage
from validator.infrastructure.db.models import MessageRow, PatientDirectory, ValidationErrorRow

ACCEPTED = ("accepted", "accepted_with_warnings")
STORAGE_TEXT = "база данных недоступна или вернула ошибку; результат проверки не сохранён"


def _guarded(method):
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except SQLAlchemyError as exc:
            raise StorageError(STORAGE_TEXT) from exc
    return wrapper


def _stored(row):
    return StoredMessage(row.id, row.source, row.fmt, row.control_id, row.status, row.received_at)


class SqlRepository:
    def __init__(self, engine):
        self.engine = engine

    @_guarded
    def save_message(self, source, fmt, control_id, status, issues):
        with Session(self.engine) as session, session.begin():
            row = MessageRow(source=source[:128], fmt=fmt, control_id=control_id[:128], status=status)
            session.add(row)
            session.flush()
            session.add_all([
                ValidationErrorRow(message_pk=row.id, rule_code=i.code, level=i.level.value, path=i.path[:128],
                                   message=i.message[:512], explanation=i.explanation[:512])
                for i in issues])
            return row.id

    @_guarded
    def is_accepted(self, control_id):
        if not control_id:
            return False
        stmt = select(MessageRow.id).where(MessageRow.control_id == control_id, MessageRow.status.in_(ACCEPTED))
        with Session(self.engine) as session:
            return session.execute(stmt.limit(1)).first() is not None

    @_guarded
    def has_patients(self):
        with Session(self.engine) as session:
            return session.execute(select(func.count()).select_from(PatientDirectory)).scalar() > 0

    @_guarded
    def has_patient(self, patient_id):
        stmt = select(PatientDirectory.patient_id).where(PatientDirectory.patient_id == patient_id)
        with Session(self.engine) as session:
            return session.execute(stmt).first() is not None

    @_guarded
    def replace_patients(self, patients):
        with Session(self.engine) as session, session.begin():
            session.execute(delete(PatientDirectory))
            session.add_all([PatientDirectory(patient_id=p.patient_id[:64], family=p.family[:128], given=p.given[:128],
                                              birth_date=p.birth_date[:16], gender=p.gender[:16]) for p in patients])
            return len(patients)

    @_guarded
    def messages_between(self, start, end):
        stmt = select(MessageRow).where(MessageRow.received_at >= start, MessageRow.received_at < end)
        with Session(self.engine) as session:
            return [_stored(row) for row in session.execute(stmt).scalars()]

    @_guarded
    def issues_between(self, start, end):
        stmt = (select(ValidationErrorRow.message_pk, ValidationErrorRow.rule_code, ValidationErrorRow.level,
                       ValidationErrorRow.path, ValidationErrorRow.message, ValidationErrorRow.explanation)
                .join(MessageRow, MessageRow.id == ValidationErrorRow.message_pk)
                .where(MessageRow.received_at >= start, MessageRow.received_at < end))
        with Session(self.engine) as session:
            return [StoredIssue(*row) for row in session.execute(stmt)]

    @_guarded
    def get_message(self, message_pk):
        with Session(self.engine) as session:
            row = session.get(MessageRow, message_pk)
            if row is None:
                return None
            stmt = select(ValidationErrorRow).where(ValidationErrorRow.message_pk == message_pk)
            issues = [StoredIssue(e.message_pk, e.rule_code, e.level, e.path, e.message, e.explanation)
                      for e in session.execute(stmt.order_by(ValidationErrorRow.id)).scalars()]
            return _stored(row), issues
