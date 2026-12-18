"""Выбор парсера по содержимому: JSON - FHIR, остальное - HL7."""
from validator.infrastructure.parsers.fhir import parse_fhir
from validator.infrastructure.parsers.hl7 import parse_hl7


def parse_message(data, source=""):
    head = data.lstrip(b"\xef\xbb\xbf\x0b \t\r\n")
    if head.startswith((b"{", b"[", b"\xff\xfe", b"\xfe\xff")):
        return parse_fhir(data, source)
    return parse_hl7(data, source)
