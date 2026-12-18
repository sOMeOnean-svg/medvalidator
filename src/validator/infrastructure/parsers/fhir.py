"""Разбор FHIR R4 (Patient, Observation, Bundle) из байтов. JSON принимается только в UTF-8."""
import json

from validator.domain.models import Issue, Item, Level, Message, ObservationData, ParseResult, PatientData

SUPPORTED = ("Patient", "Observation", "Bundle")
# Известные LOINC из config/ranges.yaml — предпочтительный код при нескольких coding
KNOWN_LOINC = {"8310-5", "8867-4", "59408-5", "8480-6", "8462-4", "15074-8"}
# component.code → LOINC для АД
COMPONENT_CODES = {
    "8480-6": "8480-6",  # systolic
    "8462-4": "8462-4",  # diastolic
    "systolic": "8480-6",
    "diastolic": "8462-4",
}


def _err(code, path, message, explanation=""):
    return Issue(code, Level.ERROR, path, message, explanation)


def _fail(issue):
    return ParseResult(None, (issue,))


def _dict(value):
    return value if isinstance(value, dict) else {}


def _has_bad_char(node):
    """Символ с кодом 0 или одиночный суррогат в любой строке документа: в PostgreSQL их не записать."""
    if isinstance(node, str):
        return "\x00" in node or any("\ud800" <= ch <= "\udfff" for ch in node)
    if isinstance(node, dict):
        return any(_has_bad_char(k) or _has_bad_char(v) for k, v in node.items())
    if isinstance(node, list):
        return any(_has_bad_char(v) for v in node)
    return False


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _text(value):
    if value is None or isinstance(value, (dict, list)):
        return ""
    return str(value).strip()


def _patient(res):
    ident, name = _dict(_first(res.get("identifier"))), _dict(_first(res.get("name")))
    return PatientData(
        identifier=Item("Patient.identifier", _text(ident.get("value"))),
        family=Item("Patient.name.family", _text(name.get("family"))),
        given=Item("Patient.name.given", _text(_first(name.get("given")))),
        birth_date=Item("Patient.birthDate", _text(res.get("birthDate"))),
        gender=Item("Patient.gender", _text(res.get("gender"))),
        resource_id=_text(res.get("id")))


def _pick_code(coding_list):
    """Выбрать код: сначала известный LOINC, иначе первый непустой."""
    if not isinstance(coding_list, list):
        coding_list = [coding_list] if coding_list else []
    codes = []
    for c in coding_list:
        code = _text(_dict(c).get("code"))
        if code:
            codes.append(code)
    for code in codes:
        if code in KNOWN_LOINC:
            return code
    return codes[0] if codes else ""


def _quantity_obs(res, path_prefix="Observation"):
    """Одно Observation с valueQuantity (или пустое)."""
    coding = _dict(res.get("code")).get("coding")
    code = _pick_code(coding)
    quantity = _dict(res.get("valueQuantity"))
    return ObservationData(
        code=Item("%s.code" % path_prefix, code),
        value=Item("%s.valueQuantity.value" % path_prefix, _text(quantity.get("value"))),
        unit=Item("%s.valueQuantity.unit" % path_prefix, _text(quantity.get("unit"))),
        status=Item("%s.status" % path_prefix, _text(res.get("status"))),
        subject=Item("%s.subject" % path_prefix, _text(_dict(res.get("subject")).get("reference"))),
        effective=Item("%s.effectiveDateTime" % path_prefix, _text(res.get("effectiveDateTime"))))


def _component_obs(res):
    """Observation с component (типично для АД): каждое component → отдельный ObservationData."""
    status = _text(res.get("status"))
    subject = _text(_dict(res.get("subject")).get("reference"))
    effective = _text(res.get("effectiveDateTime"))
    result = []
    components = res.get("component") if isinstance(res.get("component"), list) else []
    for i, comp in enumerate(components):
        if not isinstance(comp, dict):
            continue
        coding = _dict(comp.get("code")).get("coding")
        raw_code = _pick_code(coding)
        # нормализуем к LOINC если узнали
        code = COMPONENT_CODES.get(raw_code.lower() if raw_code else "", raw_code)
        if not code:
            code = raw_code
        quantity = _dict(comp.get("valueQuantity"))
        prefix = "Observation.component[%s]" % (i + 1)
        result.append(ObservationData(
            code=Item("%s.code" % prefix, code),
            value=Item("%s.valueQuantity.value" % prefix, _text(quantity.get("value"))),
            unit=Item("%s.valueQuantity.unit" % prefix, _text(quantity.get("unit"))),
            status=Item("Observation.status", status),
            subject=Item("Observation.subject", subject),
            effective=Item("Observation.effectiveDateTime", effective)))
    return result


def _observation(res):
    """valueQuantity или component (АД)."""
    quantity = _dict(res.get("valueQuantity"))
    if quantity.get("value") is not None or quantity.get("unit"):
        return [_quantity_obs(res)]
    components = res.get("component")
    if isinstance(components, list) and components:
        return _component_obs(res)
    return [_quantity_obs(res)]  # пустое — пусть правила REQ сработают


def parse_fhir(data, source=""):
    if not data.strip():
        return _fail(_err("PRS-001", "message", "сообщение пусто", "Файл или тело запроса не содержит данных."))
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return _fail(_err("ENC-001", "encoding", "FHIR JSON в UTF-16", "FHIR JSON принимается только в UTF-8."))
    if b"\x00" in data:
        return _fail(_err("ENC-004", "encoding", "управляющий символ (нулевой байт) в данных",
                          "FHIR JSON не должен содержать нулевой байт (\\x00)."))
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
    if _has_bad_char(doc):
        return _fail(_err("ENC-004", "message", "управляющий символ (нулевой код) в данных",
                          "FHIR JSON не должен содержать символ с кодом 0, "
                          "в том числе записанный как \\u0000."))
    kind = doc.get("resourceType")
    if kind not in SUPPORTED:
        return _fail(_err("PRS-004", "resourceType", "неподдерживаемый тип ресурса %s" % _text(kind),
                          "Принимаются Patient, Observation и Bundle."))
    # id с нулевым символом
    if kind == "Bundle":
        entries = doc.get("entry") if isinstance(doc.get("entry"), list) else []
        resources = [_dict(e).get("resource") for e in entries]
        resources = [r for r in resources if isinstance(r, dict)]
    else:
        resources = [doc]
    patients = tuple(_patient(r) for r in resources if r.get("resourceType") == "Patient")
    observations = []
    for r in resources:
        if r.get("resourceType") == "Observation":
            observations.extend(_observation(r))
    observations = tuple(observations)
    if kind == "Bundle" and not patients and not observations:
        return _fail(_err("PRS-004", "Bundle", "пустой Bundle: нет Patient и Observation",
                          "Bundle должен содержать хотя бы один ресурс Patient или Observation."))
    message = Message(
        fmt="fhir", source=source or "api", message_id=Item("%s.id" % kind, _text(doc.get("id"))),
        message_type=Item("resourceType", kind), charset=Item("encoding", "UTF-8"),
        patients=patients, observations=observations, in_bundle=kind == "Bundle")
    return ParseResult(message, ())
