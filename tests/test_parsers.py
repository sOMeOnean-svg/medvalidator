from pathlib import Path

from validator.infrastructure.parsers import parse_message

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def read(rel):
    return (SAMPLES / rel).read_bytes()


def test_hl7_fields_and_paths():
    result = parse_message(read("valid/oru_r01.hl7"))
    msg = result.message
    assert result.issues == () and msg.fmt == "hl7" and msg.has_obr
    assert (msg.message_id.path, msg.message_id.value) == ("MSH-10", "MSG0001")
    assert msg.source == "LAB/CITY_HOSP" and msg.charset.value == "UNICODE UTF-8"
    patient = msg.patients[0]
    assert (patient.family.path, patient.family.value, patient.given.value) == ("PID-5.1", "Иванов", "Пётр")
    obs = msg.observations[0]
    assert (obs.value.path, obs.value.value, obs.unit.value, obs.status.value) == ("OBX[1]-5", "72", "/min", "F")
    assert len(msg.observations) == 4


def test_source_parameter_overrides_msh():
    assert parse_message(read("valid/oru_r01.hl7"), "ward-7").message.source == "ward-7"


def test_fhir_bundle_is_mapped():
    msg = parse_message(read("valid/bundle.json")).message
    assert msg.fmt == "fhir" and msg.in_bundle
    assert (len(msg.patients), len(msg.observations)) == (1, 2)
    assert msg.patients[0].resource_id == "P001"
    assert msg.observations[0].subject.value == "Patient/P001"
    assert msg.observations[1].value.value == "36.6"


def test_fhir_single_resource_is_not_bundle():
    msg = parse_message(read("valid/observation.json")).message
    assert not msg.in_bundle and msg.patients == () and len(msg.observations) == 1


def test_format_is_chosen_by_content():
    assert parse_message(read("valid/patient.json")).message.fmt == "fhir"
    assert parse_message(read("valid/oru_r01.hl7")).message.fmt == "hl7"
    assert parse_message(b"  \r\n").issues[0].code == "PRS-001"


def test_mllp_framing_is_ignored():
    framed = b"\x0b" + read("valid/oru_r01.hl7") + b"\x1c\r"
    result = parse_message(framed)
    assert result.issues == () and result.message.message_id.value == "MSG0001"
