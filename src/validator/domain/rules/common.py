"""Общие помощники правил."""
import re
from datetime import datetime, timedelta, timezone

from validator.domain.models import Issue, Level

HL7_DATE = re.compile(r"\d{8}(\d{4}(\d{2})?)?")
FHIR_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
HL7_TS = re.compile(r"(\d{4})(\d{2})(\d{2})(\d{2})?(\d{2})?(\d{2})?(?:\.\d+)?([+-]\d{4})?")
NUMBER = re.compile(r"[+-]?\d+(\.\d+)?")


def empty(item):
    return not item.value.strip()


def error(code, path, message, explanation=""):
    return Issue(code, Level.ERROR, path, message, explanation)


def warning(code, path, message, explanation=""):
    return Issue(code, Level.WARNING, path, message, explanation)


def parse_date(value, fmt):
    """Дата из строки: HL7 ГГГГММДД[ЧЧММ[СС]], FHIR ГГГГ-ММ-ДД. Неверная дата - None."""
    value = value.strip()
    try:
        if fmt == "hl7" and HL7_DATE.fullmatch(value):
            return datetime.strptime(value[:8], "%Y%m%d").date()
        if fmt == "fhir" and FHIR_DATE.fullmatch(value):
            return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None
    return None


def parse_datetime(value, fmt):
    """Момент времени в UTC. HL7: ГГГГММДД[ЧЧ[ММ[СС]]][+ЗЗЗЗ]; FHIR: ISO 8601. Неверное значение - None."""
    value = value.strip()
    try:
        if fmt == "hl7":
            match = HL7_TS.fullmatch(value)
            if not match:
                return None
            year, month, day, hour, minute, second, zone = match.groups()
            moment = datetime(int(year), int(month), int(day), int(hour or 0), int(minute or 0), int(second or 0))
            if zone:
                offset = timedelta(hours=int(zone[1:3]), minutes=int(zone[3:5]))
                return (moment - (offset if zone[0] == "+" else -offset)).replace(tzinfo=timezone.utc)
            return moment.replace(tzinfo=timezone.utc)
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment.astimezone(timezone.utc) if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def to_number(value):
    value = value.strip()
    return float(value) if NUMBER.fullmatch(value) else None
