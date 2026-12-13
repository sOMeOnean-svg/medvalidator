"""Разбор FHIR R4 (Patient, Observation, Bundle) из байтов. JSON принимается только в UTF-8."""
import json

from validator.domain.models import Issue, Item, Level, Message, ObservationData, ParseResult, PatientData

SUPPORTED = ("Patient", "Observation", "Bundle")


def _err(code, path, message, explanation=""):
    return Issue(code, Level.ERROR, path, message, explanation)


def _fail(issue):
    return ParseResult(None, (issue,))


def _dict(value):
    return value if isinstance(value, dict) else {}


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _text(value):
    return "" if value is None or isinstance(value, (dict, list)) else str(value).strip()


def _patient(res):
    ident, name = _dict(_first(res.get("identifier"))), _dict(_first(res.get("name")))
    return PatientData(
        identifier=Item("Patient.identifier", _text(ident.get("value"))),
        family=Item("Patient.name.family", _text(name.get("family"))),
        given=Item("Patient.name.given", _text(_first(name.get("given")))),
        birth_date=Item("Patient.birthDate", _text(res.get("birthDate"))),
        gender=Item("Patient.gender", _text(res.get("gender"))),
        resource_id=_text(res.get("id")))


def _observation(res):
    coding = _dict(_first(_dict(res.get("code")).get("coding")))
    quantity = _dict(res.get("valueQuantity"))
    return ObservationData(
        code=Item("Observation.code", _text(coding.get("code"))),
        value=Item("Observation.valueQuantity.value", _text(quantity.get("value"))),
        unit=Item("Observation.valueQuantity.unit", _text(quantity.get("unit"))),
        status=Item("Observation.status", _text(res.get("status"))),
        subject=Item("Observation.subject", _text(_dict(res.get("subject")).get("reference"))),
        effective=Item("Observation.effectiveDateTime", _text(res.get("effectiveDateTime"))))


def parse_fhir(data, source=""):
    if not data.strip():
        return _fail(_err("PRS-001", "message", "сообщение пусто", "Файл или тело запроса не содержит данных."))
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return _fail(_err("ENC-001", "encoding", "FHIR JSON в UTF-16", "FHIR JSON принимается только в UTF-8."))
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return _fail(_err("ENC-001", "encoding", "FHIR JSON не в кодировке UTF-8",
                          "FHIR JSON принимается только в UTF-8."))
    try:
        doc = json.loads(text)
    except ValueError:
        return _fail(_err("PRS-003", "message", "JSON не разбирается", "Файл повреждён или обрезан."))
    if not isinstance(doc, dict):
        return _fail(_err("PRS-003", "message", "ожидался объект JSON", "Верхний уровень должен быть объектом."))
    kind = doc.get("resourceType")
    if kind not in SUPPORTED:
        return _fail(_err("PRS-004", "resourceType", "неподдерживаемый тип ресурса %s" % _text(kind),
                          "Принимаются Patient, Observation и Bundle."))
    if kind == "Bundle":
        entries = doc.get("entry") if isinstance(doc.get("entry"), list) else []
        resources = [_dict(e).get("resource") for e in entries]
        resources = [r for r in resources if isinstance(r, dict)]
    else:
        resources = [doc]
    message = Message(
        fmt="fhir", source=source or "api", message_id=Item("%s.id" % kind, _text(doc.get("id"))),
        message_type=Item("resourceType", kind), charset=Item("encoding", "UTF-8"),
        patients=tuple(_patient(r) for r in resources if r.get("resourceType") == "Patient"),
        observations=tuple(_observation(r) for r in resources if r.get("resourceType") == "Observation"),
        in_bundle=kind == "Bundle")
    return ParseResult(message, ())
