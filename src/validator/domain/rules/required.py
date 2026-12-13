"""REQ-001...REQ-012: обязательные поля."""
from validator.domain.rules.common import empty, error

MESSAGE_FIELDS = (("REQ-001", "message_id", "номер сообщения"), ("REQ-002", "message_type", "тип сообщения"))
PATIENT_FIELDS = (("REQ-003", "identifier", "идентификатор пациента"), ("REQ-004", "family", "фамилия"),
                  ("REQ-005", "given", "имя"), ("REQ-006", "birth_date", "дата рождения"), ("REQ-007", "gender", "пол"))
OBSERVATION_FIELDS = (("REQ-008", "code", "код показателя"), ("REQ-009", "value", "значение"),
                      ("REQ-010", "unit", "единицы"), ("REQ-011", "status", "статус показателя"),
                      ("REQ-012", "subject", "пациент показателя"))
EXPLANATION = "Поле обязательно по требованиям проекта: без него сообщение нельзя принять. Заполните его в источнике."


def _missing(code, item, title):
    return error(code, item.path, "не заполнено: %s" % title, EXPLANATION)


def check_required(message, ctx):
    issues = []
    for code, attr, title in MESSAGE_FIELDS:
        if empty(getattr(message, attr)):
            issues.append(_missing(code, getattr(message, attr), title))
    for patient in message.patients:
        for code, attr, title in PATIENT_FIELDS:
            if empty(getattr(patient, attr)):
                issues.append(_missing(code, getattr(patient, attr), title))
    for obs in message.observations:
        for code, attr, title in OBSERVATION_FIELDS:
            if attr == "subject" and message.fmt != "fhir":
                continue                      # в HL7 пациент берётся из сегмента PID
            if empty(getattr(obs, attr)):
                issues.append(_missing(code, getattr(obs, attr), title))
    return issues
