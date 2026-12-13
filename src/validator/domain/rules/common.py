"""Общие помощники правил."""
import re
from datetime import datetime

from validator.domain.models import Issue, Level

HL7_DATE = re.compile(r"\d{8}(\d{4}(\d{2})?)?")
FHIR_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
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


def to_number(value):
    value = value.strip()
    return float(value) if NUMBER.fullmatch(value) else None
