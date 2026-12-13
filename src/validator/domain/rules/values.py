"""Форматы (FMT), справочники (REF) и диапазоны (RNG)."""
from datetime import datetime, timezone

from validator.domain.rules.common import empty, error, parse_date, to_number, warning

GENDERS = {"hl7": {"M", "F", "O", "U"}, "fhir": {"male", "female", "other", "unknown"}}
STATUSES = {"hl7": {"F", "P", "C", "X", "R"},
            "fhir": {"registered", "preliminary", "final", "amended", "corrected", "cancelled",
                     "entered-in-error", "unknown"}}
SYSTOLIC, DIASTOLIC = "8480-6", "8462-4"


def check_formats(message, ctx):
    issues = []
    for p in message.patients:
        if not empty(p.birth_date) and parse_date(p.birth_date.value, message.fmt) is None:
            issues.append(error("FMT-001", p.birth_date.path, "неверный формат даты рождения",
                                "HL7: ГГГГММДД, FHIR: ГГГГ-ММ-ДД; дата должна существовать в календаре."))
    for o in message.observations:
        if not empty(o.value) and to_number(o.value.value) is None:
            issues.append(error("FMT-002", o.value.path, "значение '%s' не является числом" % o.value.value,
                                "Показатель должен быть числом с точкой, например 36.6."))
    return issues


def check_references(message, ctx):
    issues = []
    for p in message.patients:
        if not empty(p.gender) and p.gender.value not in GENDERS[message.fmt]:
            issues.append(error("REF-001", p.gender.path, "недопустимое значение пола",
                                "Допустимо: %s." % ", ".join(sorted(GENDERS[message.fmt]))))
    for o in message.observations:
        rng = ctx.config.ranges.get(o.code.value)
        if not empty(o.code) and rng is None:
            issues.append(warning("REF-002", o.code.path, "неизвестный код показателя %s" % o.code.value,
                                  "Кода нет в config/ranges.yaml: диапазон и единицы не проверены."))
        if rng is not None and not empty(o.unit) and o.unit.value not in rng.units:
            issues.append(error("REF-003", o.unit.path,
                                "единицы '%s' не подходят показателю %s" % (o.unit.value, o.code.value),
                                "Ожидается: %s." % ", ".join(rng.units)))
        if not empty(o.status) and o.status.value not in STATUSES[message.fmt]:
            issues.append(error("REF-004", o.status.path, "недопустимый статус показателя",
                                "Допустимо: %s." % ", ".join(sorted(STATUSES[message.fmt]))))
    return issues


def _age_years(born, today):
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def check_ranges(message, ctx):
    issues = []
    now = ctx.now
    for p in message.patients:
        born = parse_date(p.birth_date.value, message.fmt)
        if born is None:
            continue
        born_dt = datetime(born.year, born.month, born.day, tzinfo=timezone.utc)
        if born_dt > now + ctx.config.future_tolerance:
            issues.append(error("RNG-001", p.birth_date.path, "дата рождения в будущем",
                                "Дата рождения не может быть позже текущего момента."))
        elif _age_years(born, now.date()) > ctx.config.max_age_years:
            issues.append(error("RNG-001", p.birth_date.path, "возраст больше %s лет" % ctx.config.max_age_years,
                                "Дата рождения слишком давняя, проверьте ввод."))
    values = {SYSTOLIC: [], DIASTOLIC: []}
    for o in message.observations:
        number = to_number(o.value.value)
        rng = ctx.config.ranges.get(o.code.value)
        if rng is not None and number is not None and not rng.low <= number <= rng.high:
            issues.append(error("RNG-002", o.value.path,
                                "значение %g вне диапазона [%g; %g]" % (number, rng.low, rng.high),
                                "Границы правдоподобия для %s (не медицинская норма)." % rng.name))
        if number is not None and o.code.value in values:
            values[o.code.value].append((number, o.value.path))
    for (top, top_path), (low, _) in zip(values[SYSTOLIC], values[DIASTOLIC]):
        if top <= low:
            issues.append(error("RNG-003", top_path, "верхнее давление %g не больше нижнего %g" % (top, low),
                                "Систолическое давление должно быть больше диастолического."))
    return issues
