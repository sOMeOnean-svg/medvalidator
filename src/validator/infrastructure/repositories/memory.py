"""Хранилище в памяти: для тестов и работы без базы. Ведёт себя как SQL-реализация."""
from datetime import datetime, timezone

from validator.application.ports import StoredIssue, StoredMessage

ACCEPTED = ("accepted", "accepted_with_warnings")


class InMemoryRepository:
    def __init__(self, clock=None):
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.messages = []
        self.issues = []
        self.patients = {}

    def save_message(self, source, fmt, control_id, status, issues):
        pk = len(self.messages) + 1
        self.messages.append(StoredMessage(pk, source, fmt, control_id, status, self.clock()))
        self.issues.extend(StoredIssue(pk, i.code, i.level.value, i.path, i.message, i.explanation) for i in issues)
        return pk

    def is_accepted(self, control_id):
        return bool(control_id) and any(m.control_id == control_id and m.status in ACCEPTED for m in self.messages)

    def has_patients(self):
        return bool(self.patients)

    def has_patient(self, patient_id):
        return patient_id in self.patients

    def replace_patients(self, patients):
        self.patients = {p.patient_id: p for p in patients}
        return len(self.patients)

    def messages_between(self, start, end):
        return [m for m in self.messages if start <= m.received_at < end]

    def issues_between(self, start, end):
        ids = {m.id for m in self.messages_between(start, end)}
        return [i for i in self.issues if i.message_pk in ids]

    def get_message(self, message_pk):
        for m in self.messages:
            if m.id == message_pk:
                return m, [i for i in self.issues if i.message_pk == message_pk]
        return None
