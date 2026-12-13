"""Тесты каждого правила: верные данные, неверные и значение ровно на границе."""
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

from validator.domain.engine import decide_status, validate
from validator.domain.models import Context, Item, Level, Message, ObservationData, PatientData, Status
from validator.domain.rules import ALL_RULES
from validator.domain.rules.consistency import (check_duplicate_message, check_subject_exists, warn_no_obr,
                                                warn_unknown_patient)
from validator.domain.rules.encoding import (check_encoding_declared, check_name_scripts, check_text_integrity,
                                             looks_like_mojibake)
from validator.domain.rules.required import check_required
from validator.domain.rules.values import check_formats, check_observation_dates, check_ranges, check_references
from validator.infrastructure.config_loader import load_config

CONFIG = load_config(Path(__file__).resolve().parent.parent / "config" / "ranges.yaml")
NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
CTX = Context(now=NOW, config=CONFIG)


def pat(**over):
    base = dict(identifier=Item("PID-3", "P001"), family=Item("PID-5.1", "Иванов"), given=Item("PID-5.2", "Пётр"),
                birth_date=Item("PID-7", "19800512"), gender=Item("PID-8", "M"))
    base.update(over)
    return PatientData(**base)


def obs(**over):
    base = dict(code=Item("OBX[1]-3", "8867-4"), value=Item("OBX[1]-5", "72"), unit=Item("OBX[1]-6", "/min"),
                status=Item("OBX[1]-11", "F"), subject=Item("PID-3", "P001"))
    base.update(over)
    return ObservationData(**base)


def msg(patients=None, observations=None, **over):
    """Исправное сообщение; для FHIR значения пола и статуса по умолчанию берутся из словаря FHIR."""
    fhir = over.get("fmt") == "fhir"
    default_patient = pat(gender=Item("Patient.gender", "male")) if fhir else pat()
    default_obs = obs(status=Item("Observation.status", "final")) if fhir else obs()
    base = dict(fmt="hl7", source="LAB", message_id=Item("MSH-10", "M1"), message_type=Item("MSH-9", "ORU^R01"),
                charset=Item("MSH-18", "UNICODE UTF-8"), patients=tuple(patients or [default_patient]),
                observations=tuple(observations or [default_obs]))
    base.update(over)
    return Message(**base)


def codes(rule, message, ctx=CTX):
    return sorted(i.code for i in rule(message, ctx))


def item(value, path="X"):
    return Item(path, value)


def test_valid_message_passes_all_rules():
    assert validate(msg(), ALL_RULES, CTX) == []


# --- REQ
@pytest.mark.parametrize("attr,code", [("identifier", "REQ-003"), ("family", "REQ-004"), ("given", "REQ-005"),
                                       ("birth_date", "REQ-006"), ("gender", "REQ-007")])
@pytest.mark.parametrize("blank", ["", "   "])
def test_required_patient_fields(attr, code, blank):
    assert codes(check_required, msg(patients=[pat(**{attr: item(blank)})])) == [code]


@pytest.mark.parametrize("attr,code", [("code", "REQ-008"), ("value", "REQ-009"), ("unit", "REQ-010"),
                                       ("status", "REQ-011")])
def test_required_observation_fields(attr, code):
    assert codes(check_required, msg(observations=[obs(**{attr: item("")})])) == [code]


def test_required_message_fields_and_subject_only_for_fhir():
    assert codes(check_required, msg(message_id=item(""), message_type=item(""))) == ["REQ-001", "REQ-002"]
    blank_subject = obs(subject=item(""))
    assert codes(check_required, msg(observations=[blank_subject])) == []
    assert codes(check_required, msg(fmt="fhir", observations=[blank_subject])) == ["REQ-012"]


# --- FMT
@pytest.mark.parametrize("fmt,value,ok", [("hl7", "19800512", True), ("hl7", "198005121030", True),
                                          ("hl7", "1980-05-12", False), ("hl7", "19801340", False),
                                          ("fhir", "1980-05-12", True), ("fhir", "19800512", False),
                                          ("fhir", "1980-13-01", False)])
def test_birth_date_format(fmt, value, ok):
    result = codes(check_formats, msg(fmt=fmt, patients=[pat(birth_date=item(value))]))
    assert result == ([] if ok else ["FMT-001"])


@pytest.mark.parametrize("value,ok", [("72", True), ("72.5", True), ("-1", True), ("abc", False), ("7,2", False),
                                      ("1e3", False)])
def test_value_must_be_number(value, ok):
    assert codes(check_formats, msg(observations=[obs(value=item(value))])) == ([] if ok else ["FMT-002"])


# --- REF
@pytest.mark.parametrize("fmt,value,ok", [("hl7", "M", True), ("hl7", "X", False), ("fhir", "male", True),
                                          ("fhir", "M", False), ("fhir", "мужской", False)])
def test_gender_reference(fmt, value, ok):
    assert codes(check_references, msg(fmt=fmt, patients=[pat(gender=item(value))])) == ([] if ok else ["REF-001"])


def test_unknown_code_is_a_warning_and_skips_other_checks():
    message = msg(observations=[obs(code=item("0000-0"), unit=item("mg"), value=item("5"))])
    (issue,) = check_references(message, CTX)
    assert (issue.code, issue.level) == ("REF-002", Level.WARNING)
    assert decide_status(validate(message, ALL_RULES, CTX)) == Status.WARNINGS


@pytest.mark.parametrize("unit,ok", [("/min", True), ("уд/мин", True), ("mm[Hg]", False), ("", True)])
def test_unit_must_match_code(unit, ok):
    result = codes(check_references, msg(observations=[obs(unit=item(unit))]))
    assert result == ([] if ok else ["REF-003"])


@pytest.mark.parametrize("fmt,value,ok", [("hl7", "F", True), ("hl7", "Z", False), ("fhir", "final", True),
                                          ("fhir", "F", False)])
def test_status_reference(fmt, value, ok):
    result = codes(check_references, msg(fmt=fmt, observations=[obs(status=item(value))]))
    assert result == ([] if ok else ["REF-004"])


# --- RNG
@pytest.mark.parametrize("birth,ok", [("20261212", True),       # сегодня
                                      ("20261213", False),      # завтра
                                      ("18951213", True),       # ровно 130 лет (день рождения ещё не наступил)
                                      ("18951212", False),      # исполнился 131 год
                                      ("18961212", True)])
def test_birth_date_range(birth, ok):
    assert codes(check_ranges, msg(patients=[pat(birth_date=item(birth))])) == ([] if ok else ["RNG-001"])


@pytest.mark.parametrize("code", sorted(CONFIG.ranges))
def test_value_range_boundaries(code):
    rng = CONFIG.ranges[code]

    def check(value):
        return codes(check_ranges, msg(observations=[obs(code=item(code), value=item(str(value)))]))
    assert check(rng.low) == [] and check(rng.high) == []
    assert check(rng.low - 0.1) == ["RNG-002"] and check(rng.high + 0.1) == ["RNG-002"]


def pressure(top, low):
    return [obs(code=item("8480-6"), value=item(top, "OBX[1]-5")),
            obs(code=item("8462-4"), value=item(low, "OBX[2]-5"))]


@pytest.mark.parametrize("top,low,ok", [("120", "80", True), ("81", "80", True), ("80", "80", False),
                                        ("80", "120", False)])
def test_systolic_must_exceed_diastolic(top, low, ok):
    assert codes(check_ranges, msg(observations=pressure(top, low))) == ([] if ok else ["RNG-003"])


def test_systolic_alone_is_not_compared():
    assert codes(check_ranges, msg(observations=[obs(code=item("8480-6"), value=item("120"))])) == []


@pytest.mark.parametrize("fmt,value,code", [
    ("hl7", "20261212120500", None),             # ровно now + 5 минут: допустимо
    ("hl7", "20261212120501", "RNG-004"),        # на секунду позже допуска
    ("hl7", "20261212130500+0100", None),        # часовой пояс учитывается: 12:05 UTC
    ("hl7", "20261212130501+0100", "RNG-004"),
    ("hl7", "20261212", None),                   # только дата
    ("hl7", "12.12.2026", "FMT-003"),
    ("hl7", "20261340120000", "FMT-003"),        # такого месяца нет
    ("fhir", "2026-12-12T12:05:00Z", None),
    ("fhir", "2026-12-12T12:05:01Z", "RNG-004"),
    ("fhir", "2026-12-12T13:05:00+01:00", None),
    ("fhir", "2026-12-12", None),
    ("fhir", "вчера", "FMT-003"),
])
def test_observation_date(fmt, value, code):
    message = msg(fmt=fmt, observations=[obs(effective=item(value))])
    assert codes(check_observation_dates, message) == ([code] if code else [])


def test_observation_date_is_optional():
    assert codes(check_observation_dates, msg(observations=[obs(effective=item(""))])) == []


# --- CON, WRN
def test_duplicate_message_id():
    seen = Context(now=NOW, config=CONFIG, seen_message_ids=frozenset(["M1"]))
    assert codes(check_duplicate_message, msg(), seen) == ["CON-001"]
    assert codes(check_duplicate_message, msg(message_id=item("M2")), seen) == []


def bundle(subject, patients=None):
    return msg(fmt="fhir", in_bundle=True, patients=patients or [pat(resource_id="P001")],
               observations=[obs(subject=item(subject))])


def test_subject_must_exist_in_bundle_or_directory():
    assert codes(check_subject_exists, bundle("Patient/P001")) == []
    assert codes(check_subject_exists, bundle("Patient/P999")) == ["CON-002"]
    known = Context(now=NOW, config=CONFIG, known_patients=frozenset(["P999"]))
    assert codes(check_subject_exists, bundle("Patient/P999"), known) == []
    assert codes(check_subject_exists, replace(bundle("Patient/P999"), in_bundle=False)) == []


def test_missing_obr_is_warning_only_for_hl7():
    assert codes(warn_no_obr, msg(has_obr=False)) == ["WRN-001"]
    assert codes(warn_no_obr, msg(has_obr=True)) == []
    assert codes(warn_no_obr, msg(fmt="fhir", has_obr=False)) == []


def test_unknown_patient_checked_only_when_directory_loaded():
    assert codes(warn_unknown_patient, msg()) == []
    directory = Context(now=NOW, config=CONFIG, known_patients=frozenset(["P777"]))
    assert codes(warn_unknown_patient, msg(), directory) == ["WRN-002"]
    assert codes(warn_unknown_patient, msg(patients=[pat(identifier=item("P777"))]), directory) == []


# --- ENC
def test_mojibake_detection():
    broken = "Петров".encode("utf-8").decode("cp1251")
    assert looks_like_mojibake(broken)
    assert not any(looks_like_mojibake(t) for t in ("Петров", "Пётр", "Иванов", "Ivanov", "", "О'Нил"))
    assert codes(check_text_integrity, msg(patients=[pat(family=item(broken))])) == ["ENC-003"]


@pytest.mark.parametrize("name,ok", [("Иванов", True), ("Иванов\x07", False), ("Ива\x00нов", False),
                                     ("Ив\tанов", True)])
def test_control_characters(name, ok):
    result = codes(check_text_integrity, msg(patients=[pat(family=item(name))]))
    assert result == ([] if ok else ["ENC-004"])


def test_missing_charset_is_warning_only_for_hl7():
    assert codes(check_encoding_declared, msg(charset=item(""))) == ["ENC-005"]
    assert codes(check_encoding_declared, msg()) == []
    assert codes(check_encoding_declared, msg(fmt="fhir", charset=item(""))) == []


@pytest.mark.parametrize("family,ok", [("Иванов", True), ("Ivanov", True), ("Иvанов", False),
                                       ("Иванов-Petrov", True)])
def test_mixed_scripts_in_one_word(family, ok):
    result = codes(check_name_scripts, msg(patients=[pat(family=item(family))]))
    assert result == ([] if ok else ["ENC-006"])
    issues = check_name_scripts(msg(patients=[pat(family=item("Иvанов"))]), CTX)
    assert issues and all(i.level == Level.WARNING for i in issues)
