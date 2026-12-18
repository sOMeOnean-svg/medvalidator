"""Разбор HL7 v2 (ORU^R01) из байтов. Кодировка берётся из MSH-18 и сравнивается с фактической."""
import re

from validator.domain.models import Issue, Item, Level, Message, ObservationData, ParseResult, PatientData

UTF8_NAMES = {"", "UNICODE UTF-8", "UTF-8"}
KNOWN_CHARSETS = UTF8_NAMES | {"ASCII", "8859/1"}


def _err(code, path, message, explanation=""):
    return Issue(code, Level.ERROR, path, message, explanation)


def _fail(*issues):
    return ParseResult(None, tuple(issues))


def _field(seg, n):
    """HL7-нумерация: у MSH первое поле - сам разделитель, поэтому смещение особое."""
    idx = n - 1 if seg[0] == "MSH" else n
    return seg[idx] if idx < len(seg) else ""


def _comp(value, n):
    parts = value.split("^")
    return parts[n - 1] if n - 1 < len(parts) else ""


def _item(path, value):
    return Item(path, value.strip())


def _declared_charset(data):
    head = data.lstrip(b"\xef\xbb\xbf\x0b \t\r\n")
    if not head.startswith(b"MSH"):
        return ""
    first = re.split(rb"[\r\n]", head, maxsplit=1)[0].decode("latin-1").split("|")
    return first[17].split("^")[0].strip() if len(first) > 17 else ""


def _decode(data, declared, issues):
    """Возвращает текст или None, если дальше разбирать нельзя (ENC-001)."""
    key = declared.upper()
    if key == "8859/1":
        if data.isascii():
            return data.decode("latin-1")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return data.decode("latin-1")
        issues.append(_err("ENC-002", "MSH-18", "заявлена кодировка 8859/1, но данные в UTF-8",
                           "Укажите в MSH-18 UNICODE UTF-8 или сохраните текст в Latin-1."))
        return text
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        if key in UTF8_NAMES:
            title = declared or "UTF-8 по умолчанию"
            issues.append(_err("ENC-001", "MSH-18", "байты не декодируются как UTF-8",
                               "Заявлена кодировка %s, но данные в другой кодировке." % title))
            return None
        text = data.decode("utf-8", errors="replace")
    if key == "ASCII" and not data.isascii():
        issues.append(_err("ENC-002", "MSH-18", "заявлена кодировка ASCII, но в тексте есть символы вне ASCII",
                           "Укажите в MSH-18 UNICODE UTF-8 или сохраните текст в ASCII."))
    elif key not in KNOWN_CHARSETS:
        issues.append(_err("ENC-002", "MSH-18", "кодировка %s не поддерживается" % declared,
                           "Поддерживаются: UNICODE UTF-8, ASCII, 8859/1."))
    return text


def _segments(text):
    lines = [line.strip("\x0b\x1c\ufeff") for line in re.split(r"[\r\n]+", text)]
    return [line.split("|") for line in lines if line]


def parse_hl7(data, source=""):
    if not data.strip():
        return _fail(_err("PRS-001", "message", "сообщение пусто", "Файл или тело запроса не содержит данных."))
    if b"\x00" in data:
        return _fail(_err("ENC-004", "message", "управляющий символ (нулевой байт) в данных",
                          "Сообщение не должно содержать нулевой байт (\\x00): его нельзя сохранить в базе."))
    issues = []
    text = _decode(data, _declared_charset(data), issues)
    if text is None:
        return _fail(*issues)
    segments = _segments(text)
    names = {seg[0] for seg in segments}
    missing = [name for name in ("MSH", "PID", "OBX") if name not in names]
    if missing:
        return _fail(*issues, _err("PRS-002", "message", "сообщение обрезано или неполно: нет %s" % ", ".join(missing),
                                   "В ORU^R01 обязательны сегменты MSH, PID и хотя бы один OBX."))
    msh = next(s for s in segments if s[0] == "MSH")
    msg_type = _field(msh, 9).strip()
    if msg_type and msg_type.split("^")[:2] != ["ORU", "R01"]:
        return _fail(*issues, _err("PRS-004", "MSH-9", "неподдерживаемый тип сообщения %s" % msg_type,
                                   "Принимается только ORU^R01."))
    patients = []
    for i, pid in enumerate((s for s in segments if s[0] == "PID"), 1):
        prefix = "PID" if i == 1 else "PID[%s]" % i
        patient_id = _comp(_field(pid, 3), 1)
        patients.append(PatientData(
            identifier=_item("%s-3" % prefix, patient_id),
            family=_item("%s-5.1" % prefix, _comp(_field(pid, 5), 1)),
            given=_item("%s-5.2" % prefix, _comp(_field(pid, 5), 2)),
            birth_date=_item("%s-7" % prefix, _field(pid, 7)),
            gender=_item("%s-8" % prefix, _field(pid, 8))))
    primary_id = patients[0].identifier.value if patients else ""
    observations = []
    for i, obx in enumerate((s for s in segments if s[0] == "OBX"), 1):
        observations.append(ObservationData(
            code=_item("OBX[%s]-3" % i, _comp(_field(obx, 3), 1)), value=_item("OBX[%s]-5" % i, _field(obx, 5)),
            unit=_item("OBX[%s]-6" % i, _field(obx, 6)), status=_item("OBX[%s]-11" % i, _field(obx, 11)),
            subject=_item("PID-3", primary_id), effective=_item("OBX[%s]-14" % i, _field(obx, 14))))
    origin = source or "/".join(v for v in (_field(msh, 3).strip(), _field(msh, 4).strip()) if v)
    message = Message(fmt="hl7", source=origin or "unknown", message_id=_item("MSH-10", _field(msh, 10)),
                      message_type=_item("MSH-9", msg_type), charset=_item("MSH-18", _declared_charset(data)),
                      patients=tuple(patients), observations=tuple(observations), has_obr="OBR" in names)
    return ParseResult(message, tuple(issues))
