"""Создаёт образцы сообщений в samples/ и файл ожидаемых результатов samples/expected.json.

Все данные вымышленные. Запуск: python scripts/make_samples.py
Ожидание для каждого файла: статус сообщения и коды правил, которые должны сработать.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "samples"
OBX_OK = (("8867-4", "Heart rate", "72", "/min"), ("8310-5", "Body temp", "36.6", "Cel"),
          ("8480-6", "Systolic BP", "120", "mm[Hg]"), ("8462-4", "Diastolic BP", "80", "mm[Hg]"))
OBX_EDGE = (("8867-4", "Heart rate", "20", "/min"), ("8867-4", "Heart rate", "250", "/min"),
            ("8310-5", "Body temp", "30.0", "Cel"), ("8310-5", "Body temp", "45.0", "Cel"),
            ("59408-5", "SpO2", "50", "%"), ("59408-5", "SpO2", "100", "%"),
            ("15074-8", "Glucose", "1", "mmol/L"), ("15074-8", "Glucose", "40", "mmol/L"),
            ("8480-6", "Systolic BP", "250", "mm[Hg]"), ("8462-4", "Diastolic BP", "30", "mm[Hg]"))
CASES = []


def hl7(msg_id="MSG0001", charset="UNICODE UTF-8", name="Иванов^Пётр", pid3="P001^^^HOSP", birth="19800512",
        sex="M", obx=OBX_OK, obr=True, status="F", msg_type="ORU^R01", effective=""):
    lines = ["MSH|^~\\&|LAB|CITY_HOSP|EMR|HOSP|20261212100000||%s|%s|P|2.5||||||%s" % (msg_type, msg_id, charset),
             "PID|1||%s||%s||%s|%s" % (pid3, name, birth, sex)]
    if obr:
        lines.append("OBR|1|||8867-4^Heart rate^LN")
    for i, (code, label, value, unit) in enumerate(obx, 1):
        tail = "|||%s" % effective if effective else ""
        lines.append("OBX|%s|NM|%s^%s^LN||%s|%s|||||%s%s" % (i, code, label, value, unit, status, tail))
    return "\r".join(lines) + "\r"


def patient(pid="P001", family="Иванов", given="Пётр", birth="1980-05-12", gender="male"):
    return {"resourceType": "Patient", "id": pid, "identifier": [{"system": "urn:hosp:patient", "value": pid}],
            "name": [{"family": family, "given": [given]}], "birthDate": birth, "gender": gender}


def observation(oid="OBS001", code="8867-4", display="Heart rate", value=72, unit="/min", status="final",
                subject="Patient/P001", effective="2026-12-12T10:00:00Z"):
    return {"resourceType": "Observation", "id": oid, "status": status,
            "code": {"coding": [{"system": "http://loinc.org", "code": code, "display": display}]},
            "subject": {"reference": subject}, "effectiveDateTime": effective,
            "valueQuantity": {"value": value, "unit": unit, "system": "http://unitsofmeasure.org", "code": unit}}


def bundle(*resources, bid="BND001"):
    return {"resourceType": "Bundle", "id": bid, "type": "collection", "entry": [{"resource": r} for r in resources]}


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2)


INVALID_COUNT = [0]
SHARED = ("MSG0001", "P001", "OBS001", "BND001")


def make_unique(raw, n):
    """Неверные образцы получают свои номера сообщения и идентификаторы: при проверке папки valid,
    а затем invalid лишняя ошибка CON-001 («повтор номера») не появляется."""
    utf16 = raw[:2] in (b"\xff\xfe", b"\xfe\xff")
    text = raw.decode("utf-16") if utf16 else raw.decode("latin-1")
    for token, repl in (("MSG0001", "MSG%04d" % (100 + n)), ("P001", "P%03d" % (100 + n)),
                        ("OBS001", "OBS%03d" % (100 + n)), ("BND001", "BND%03d" % (100 + n))):
        text = text.replace(token, repl)
    return text.encode("utf-16") if utf16 else text.encode("latin-1")


def add(rel, data, status, codes=(), after=None):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = data.encode("utf-8") if isinstance(data, str) else data
    if rel.startswith("invalid/") and after is None:
        INVALID_COUNT[0] += 1
        raw = make_unique(raw, INVALID_COUNT[0])
    path.write_bytes(raw)
    CASES.append({"file": rel, "status": status, "codes": sorted(codes), "after": after})


def build():
    A, W, R = "accepted", "accepted_with_warnings", "rejected"
    add("valid/oru_r01.hl7", hl7(), A)
    add("valid/oru_r01_boundary.hl7", hl7(msg_id="MSG0002", obx=OBX_EDGE), A)
    add("valid/oru_r01_with_time.hl7", hl7(msg_id="MSG0003", effective="20261212100000"), A)
    add("valid/oru_r01_latin1.hl7", hl7(msg_id="MSG0004", charset="8859/1", name="Müller^Jürgen").encode("latin-1"), A)
    add("valid/patient.json", dump(patient()), A)
    add("valid/observation.json", dump(observation()), A)
    temperature = observation("OBS002", "8310-5", "Body temp", 36.6, "Cel")
    add("valid/bundle.json", dump(bundle(patient(), observation(), temperature)), A)
    # HL7: обязательные поля
    add("invalid/hl7_no_message_id.hl7", hl7(msg_id=""), R, ["REQ-001"])
    add("invalid/hl7_no_patient_id.hl7", hl7(pid3=""), R, ["REQ-003"])
    add("invalid/hl7_no_family.hl7", hl7(name="^Пётр"), R, ["REQ-004"])
    add("invalid/hl7_no_birth_date.hl7", hl7(birth=""), R, ["REQ-006"])
    add("invalid/hl7_no_gender.hl7", hl7(sex=""), R, ["REQ-007"])
    add("invalid/hl7_no_unit.hl7", hl7(obx=(("8867-4", "Heart rate", "72", ""),)), R, ["REQ-010"])
    add("invalid/hl7_no_status.hl7", hl7(status=""), R, ["REQ-011"])
    add("invalid/hl7_no_obr.hl7", hl7(obr=False), W, ["WRN-001"])
    # HL7: формат, справочники, диапазоны
    add("invalid/hl7_bad_birth_format.hl7", hl7(birth="12.05.1980"), R, ["FMT-001"])
    add("invalid/hl7_not_a_number.hl7", hl7(obx=(("8867-4", "Heart rate", "abc", "/min"),)), R, ["FMT-002"])
    add("invalid/hl7_bad_gender.hl7", hl7(sex="X"), R, ["REF-001"])
    add("invalid/hl7_unknown_code.hl7", hl7(obx=(("0000-0", "Unknown", "5", "mg"),)), W, ["REF-002"])
    add("invalid/hl7_wrong_unit.hl7", hl7(obx=(("8867-4", "Heart rate", "72", "mm[Hg]"),)), R, ["REF-003"])
    add("invalid/hl7_bad_status.hl7", hl7(status="Z"), R, ["REF-004"])
    add("invalid/hl7_birth_in_future.hl7", hl7(birth="20991231"), R, ["RNG-001"])
    add("invalid/hl7_pulse_too_high.hl7", hl7(obx=(("8867-4", "Heart rate", "720", "/min"),)), R, ["RNG-002"])
    add("invalid/hl7_pulse_251.hl7", hl7(obx=(("8867-4", "Heart rate", "251", "/min"),)), R, ["RNG-002"])
    add("invalid/hl7_pulse_19.hl7", hl7(obx=(("8867-4", "Heart rate", "19", "/min"),)), R, ["RNG-002"])
    add("invalid/hl7_systolic_below_diastolic.hl7",
        hl7(obx=(("8480-6", "Systolic BP", "80", "mm[Hg]"), ("8462-4", "Diastolic BP", "120", "mm[Hg]"))),
        R, ["RNG-003"])
    add("invalid/hl7_duplicate_id.hl7", hl7(), R, ["CON-001"], after="valid/oru_r01.hl7")
    add("invalid/hl7_effective_in_future.hl7", hl7(effective="20991231120000"), R, ["RNG-004"])
    add("invalid/hl7_bad_effective_format.hl7", hl7(effective="12.12.2026"), R, ["FMT-003"])
    add("invalid/hl7_declared_latin1_actual_utf8.hl7", hl7(charset="8859/1"), R, ["ENC-002"])
    # HL7: кодировки
    add("invalid/hl7_not_utf8.hl7", hl7().encode("cp1251"), R, ["ENC-001"])
    add("invalid/hl7_charset_mismatch.hl7", hl7(charset="ASCII"), R, ["ENC-002"])
    add("invalid/hl7_mojibake.hl7", hl7(name="%s^Пётр" % "Петров".encode("utf-8").decode("cp1251")), R, ["ENC-003"])
    add("invalid/hl7_control_char.hl7", hl7(name="Иванов\x07^Пётр"), R, ["ENC-004"])
    add("invalid/hl7_no_charset.hl7", hl7(charset=""), W, ["ENC-005"])
    add("invalid/hl7_mixed_script.hl7", hl7(name="Иvанов^Пётр"), W, ["ENC-006"])
    # HL7: структура
    add("invalid/hl7_truncated.hl7", hl7()[:hl7().index("PID") + 15], R, ["PRS-002"])
    add("invalid/hl7_wrong_type.hl7", hl7(msg_type="ADT^A01"), R, ["PRS-004"])
    add("invalid/empty.hl7", b"", R, ["PRS-001"])
    # FHIR
    no_gender, no_name, no_birth = patient(), patient(), patient()
    del no_gender["gender"], no_name["name"], no_birth["birthDate"]
    no_status, no_subject = observation(), observation()
    del no_status["status"], no_subject["subject"]
    add("invalid/fhir_patient_no_gender.json", dump(no_gender), R, ["REQ-007"])
    add("invalid/fhir_patient_no_name.json", dump(no_name), R, ["REQ-004", "REQ-005"])
    add("invalid/fhir_patient_no_birth_date.json", dump(no_birth), R, ["REQ-006"])
    add("invalid/fhir_patient_bad_gender.json", dump(patient(gender="мужской")), R, ["REF-001"])
    add("invalid/fhir_observation_no_status.json", dump(no_status), R, ["REQ-011"])
    add("invalid/fhir_observation_no_subject.json", dump(no_subject), R, ["REQ-012"])
    add("invalid/fhir_glucose_too_high.json", dump(observation("OBS003", "15074-8", "Glucose", 90, "mmol/L")),
        R, ["RNG-002"])
    add("invalid/fhir_wrong_unit.json", dump(observation("OBS004", "15074-8", "Glucose", 5, "mg/dL")), R, ["REF-003"])
    add("invalid/fhir_bundle_unknown_subject.json",
        dump(bundle(patient(), observation(subject="Patient/P999"))), R, ["CON-002"])
    add("invalid/fhir_effective_in_future.json", dump(observation("OBS005", effective="2099-12-31T12:00:00Z")),
        R, ["RNG-004"])
    add("invalid/fhir_bad_effective_format.json", dump(observation("OBS006", effective="вчера")), R, ["FMT-003"])
    add("invalid/fhir_not_utf8.json", dump(patient()).encode("cp1251"), R, ["ENC-001"])
    add("invalid/fhir_utf16.json", dump(patient()).encode("utf-16"), R, ["ENC-001"])
    add("invalid/fhir_broken.json", '{"resourceType": "Patient", "id": ', R, ["PRS-003"])
    add("invalid/fhir_unsupported_type.json", dump({"resourceType": "Encounter", "id": "E1"}), R, ["PRS-004"])
    add("invalid/empty.json", b"", R, ["PRS-001"])


def write_expected():
    (ROOT / "expected.json").write_text(json.dumps(CASES, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = ["# Образцы сообщений", "",
            "Все данные вымышленные. Создаются скриптом `scripts/make_samples.py`.",
            "Ожидаемые результаты - в `expected.json`.",
            "", "| Файл | Ожидаемый статус | Коды правил | Условие |", "|---|---|---|---|"]
    for c in CASES:
        rows.append("| %s | %s | %s | %s |" % (c["file"], c["status"], ", ".join(c["codes"]) or "-",
                                               ("после " + c["after"]) if c["after"] else ""))
    (ROOT / "README.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
    write_expected()
    print("создано образцов: %s" % len(CASES))
