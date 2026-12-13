"""Согласованность (CON) и предупреждения (WRN)."""
from validator.domain.rules.common import empty, error, warning


def check_duplicate_message(message, ctx):
    if not empty(message.message_id) and message.message_id.value in ctx.seen_message_ids:
        return [error("CON-001", message.message_id.path, "номер сообщения уже принимался",
                      "Повторная отправка того же сообщения: проверьте источник.")]
    return []


def _patient_ids(message):
    ids = set()
    for p in message.patients:
        ids.update(v for v in (p.identifier.value, p.resource_id) if v)
    return ids


def check_subject_exists(message, ctx):
    """CON-002: в Bundle показатель должен ссылаться на пациента из этого Bundle или справочника 1С."""
    if message.fmt != "fhir" or not message.in_bundle:
        return []
    in_bundle = _patient_ids(message)
    issues = []
    for o in message.observations:
        ref = o.subject.value.split("/")[-1]
        if ref and ref not in in_bundle and ref not in ctx.known_patients:
            issues.append(error("CON-002", o.subject.path, "пациент из ссылки не найден",
                                "Пациента нет ни в Bundle, ни в справочнике 1С."))
    return issues


def warn_no_obr(message, ctx):
    if message.fmt == "hl7" and not message.has_obr:
        return [warning("WRN-001", "OBR", "в сообщении нет сегмента OBR",
                        "Сегмент не обязателен, но обычно описывает заказ исследования.")]
    return []


def warn_unknown_patient(message, ctx):
    """WRN-002: проверяется, только если справочник пациентов из 1С загружен."""
    if not ctx.known_patients:
        return []
    candidates = [(p.identifier.path, p.identifier.value) for p in message.patients]
    if not message.patients:
        candidates = [(o.subject.path, o.subject.value.split("/")[-1]) for o in message.observations]
    return [warning("WRN-002", path, "пациент не найден в справочнике 1С", "Проверьте идентификатор пациента.")
            for path, value in candidates if value and value not in ctx.known_patients]
