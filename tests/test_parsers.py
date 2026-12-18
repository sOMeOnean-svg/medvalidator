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
    assert (obs.effective.path, obs.effective.value) == ("OBX[1]-14", "")


def test_effective_time_is_read_in_both_formats():
    hl7 = parse_message(read("valid/oru_r01_with_time.hl7")).message
    assert (hl7.observations[0].effective.path, hl7.observations[0].effective.value) == ("OBX[1]-14", "20261212100000")
    fhir = parse_message(read("valid/observation.json")).message
    assert fhir.observations[0].effective.value == "2026-12-12T10:00:00Z"
    assert fhir.observations[0].effective.path == "Observation.effectiveDateTime"


def test_latin1_message_is_decoded_correctly():
    result = parse_message(read("valid/oru_r01_latin1.hl7"))
    assert result.issues == () and result.message.patients[0].family.value == "Müller"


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


def test_empty_bundle_is_rejected():
    data = b'{"resourceType":"Bundle","type":"collection","entry":[]}'
    result = parse_message(data)
    assert result.message is None
    assert any(i.code == "PRS-004" for i in result.issues)


def test_fhir_null_byte_in_id_is_rejected():
    data = b'{"resourceType":"Patient","id":"P\x001","gender":"male"}'
    result = parse_message(data)
    assert result.message is None
    assert any(i.code in ("ENC-004", "PRS-003") for i in result.issues)


def test_fhir_coding_prefers_known_loinc():
    data = (
        b'{"resourceType":"Observation","status":"final",'
        b'"code":{"coding":[{"system":"http://example.org","code":"local"},'
        b'{"system":"http://loinc.org","code":"8867-4"}]},'
        b'"valueQuantity":{"value":72,"unit":"/min"},'
        b'"subject":{"reference":"Patient/P001"}}'
    )
    msg = parse_message(data).message
    assert msg is not None
    assert msg.observations[0].code.value == "8867-4"


def test_hl7_null_byte_is_rejected():
    data = read("valid/oru_r01.hl7").replace("Иванов".encode(), "Ив\x00анов".encode())
    result = parse_message(data)
    assert result.message is None
    assert [i.code for i in result.issues] == ["ENC-004"]


def test_json_array_gives_prs_003():
    result = parse_message(b"[1, 2]")
    assert result.message is None
    assert result.issues[0].code == "PRS-003"


def test_fhir_lone_surrogate_is_rejected():
    data = b'{"resourceType":"Patient","id":"P\\ud800","gender":"male"}'
    result = parse_message(data)
    assert result.message is None
    assert [i.code for i in result.issues] == ["ENC-004"]


def test_fhir_component_pressure_is_parsed():
    data = (b'{"resourceType":"Observation","id":"O1","status":"final",'
            b'"subject":{"reference":"Patient/P001"},"code":{"coding":[{"code":"85354-9"}]},'
            b'"component":[{"code":{"coding":[{"code":"8480-6"}]},"valueQuantity":{"value":120,"unit":"mm[Hg]"}},'
            b'{"code":{"coding":[{"code":"8462-4"}]},"valueQuantity":{"value":80,"unit":"mm[Hg]"}}]}')
    msg = parse_message(data).message
    assert [o.code.value for o in msg.observations] == ["8480-6", "8462-4"]
    assert [o.value.value for o in msg.observations] == ["120", "80"]
