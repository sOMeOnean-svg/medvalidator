"""Интерфейс хранилища и обмениваемые с ним записи. Реализации лежат в infrastructure/repositories."""
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


class StorageError(Exception):
    """Хранилище недоступно или вернуло ошибку. Текст безопасен для показа пользователю."""


@dataclass(frozen=True)
class StoredMessage:
    id: int
    source: str
    fmt: str
    control_id: str
    status: str
    received_at: datetime


@dataclass(frozen=True)
class StoredIssue:
    message_pk: int
    rule_code: str
    level: str
    path: str = ""
    message: str = ""
    explanation: str = ""


@dataclass(frozen=True)
class PatientRecord:
    patient_id: str
    family: str = ""
    given: str = ""
    birth_date: str = ""
    gender: str = ""


class Spool(Protocol):
    """Временное хранилище результатов, которые не удалось записать в базу (она была недоступна)."""

    def put(self, record) -> str: ...

    def pending(self) -> list: ...

    def read(self, token) -> dict: ...

    def remove(self, token) -> None: ...


class Repository(Protocol):
    def save_message(self, source, fmt, control_id, status, issues) -> int: ...

    def is_accepted(self, control_id) -> bool: ...

    def has_patients(self) -> bool: ...

    def has_patient(self, patient_id) -> bool: ...

    def replace_patients(self, patients) -> int: ...

    def messages_between(self, start, end) -> list: ...

    def issues_between(self, start, end) -> list: ...

    def get_message(self, message_pk): ...
