# Образцы сообщений

Все данные вымышленные. Создаются скриптом `scripts/make_samples.py`.
Ожидаемые результаты - в `expected.json`.

| Файл | Ожидаемый статус | Коды правил | Условие |
|---|---|---|---|
| valid/oru_r01.hl7 | accepted | - |  |
| valid/oru_r01_boundary.hl7 | accepted | - |  |
| valid/oru_r01_with_time.hl7 | accepted | - |  |
| valid/oru_r01_latin1.hl7 | accepted | - |  |
| valid/patient.json | accepted | - |  |
| valid/observation.json | accepted | - |  |
| valid/bundle.json | accepted | - |  |
| invalid/hl7_no_message_id.hl7 | rejected | REQ-001 |  |
| invalid/hl7_no_patient_id.hl7 | rejected | REQ-003 |  |
| invalid/hl7_no_family.hl7 | rejected | REQ-004 |  |
| invalid/hl7_no_birth_date.hl7 | rejected | REQ-006 |  |
| invalid/hl7_no_gender.hl7 | rejected | REQ-007 |  |
| invalid/hl7_no_unit.hl7 | rejected | REQ-010 |  |
| invalid/hl7_no_status.hl7 | rejected | REQ-011 |  |
| invalid/hl7_no_obr.hl7 | accepted_with_warnings | WRN-001 |  |
| invalid/hl7_bad_birth_format.hl7 | rejected | FMT-001 |  |
| invalid/hl7_not_a_number.hl7 | rejected | FMT-002 |  |
| invalid/hl7_bad_gender.hl7 | rejected | REF-001 |  |
| invalid/hl7_unknown_code.hl7 | accepted_with_warnings | REF-002 |  |
| invalid/hl7_wrong_unit.hl7 | rejected | REF-003 |  |
| invalid/hl7_bad_status.hl7 | rejected | REF-004 |  |
| invalid/hl7_birth_in_future.hl7 | rejected | RNG-001 |  |
| invalid/hl7_pulse_too_high.hl7 | rejected | RNG-002 |  |
| invalid/hl7_pulse_251.hl7 | rejected | RNG-002 |  |
| invalid/hl7_pulse_19.hl7 | rejected | RNG-002 |  |
| invalid/hl7_systolic_below_diastolic.hl7 | rejected | RNG-003 |  |
| invalid/hl7_duplicate_id.hl7 | rejected | CON-001 | после valid/oru_r01.hl7 |
| invalid/hl7_effective_in_future.hl7 | rejected | RNG-004 |  |
| invalid/hl7_bad_effective_format.hl7 | rejected | FMT-003 |  |
| invalid/hl7_declared_latin1_actual_utf8.hl7 | rejected | ENC-002 |  |
| invalid/hl7_not_utf8.hl7 | rejected | ENC-001 |  |
| invalid/hl7_charset_mismatch.hl7 | rejected | ENC-002 |  |
| invalid/hl7_mojibake.hl7 | rejected | ENC-003 |  |
| invalid/hl7_control_char.hl7 | rejected | ENC-004 |  |
| invalid/hl7_no_charset.hl7 | accepted_with_warnings | ENC-005 |  |
| invalid/hl7_mixed_script.hl7 | accepted_with_warnings | ENC-006 |  |
| invalid/hl7_truncated.hl7 | rejected | PRS-002 |  |
| invalid/hl7_wrong_type.hl7 | rejected | PRS-004 |  |
| invalid/empty.hl7 | rejected | PRS-001 |  |
| invalid/fhir_patient_no_gender.json | rejected | REQ-007 |  |
| invalid/fhir_patient_no_name.json | rejected | REQ-004, REQ-005 |  |
| invalid/fhir_patient_no_birth_date.json | rejected | REQ-006 |  |
| invalid/fhir_patient_bad_gender.json | rejected | REF-001 |  |
| invalid/fhir_observation_no_status.json | rejected | REQ-011 |  |
| invalid/fhir_observation_no_subject.json | rejected | REQ-012 |  |
| invalid/fhir_glucose_too_high.json | rejected | RNG-002 |  |
| invalid/fhir_wrong_unit.json | rejected | REF-003 |  |
| invalid/fhir_bundle_unknown_subject.json | rejected | CON-002 |  |
| invalid/fhir_effective_in_future.json | rejected | RNG-004 |  |
| invalid/fhir_bad_effective_format.json | rejected | FMT-003 |  |
| invalid/fhir_not_utf8.json | rejected | ENC-001 |  |
| invalid/fhir_utf16.json | rejected | ENC-001 |  |
| invalid/fhir_broken.json | rejected | PRS-003 |  |
| invalid/fhir_unsupported_type.json | rejected | PRS-004 |  |
| invalid/empty.json | rejected | PRS-001 |  |
