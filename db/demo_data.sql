-- Демонстрационные данные под текущую схему. Можно запускать повторно.
-- Удаляем только ранее вставленные демо-записи по control_id.

DELETE FROM validation_error
WHERE message_pk IN (SELECT id FROM message WHERE control_id LIKE 'DEMO-%');

DELETE FROM message WHERE control_id LIKE 'DEMO-%';

INSERT INTO message (source, fmt, control_id, status, received_at) VALUES
    ('lab', 'hl7', 'DEMO-OK-001', 'accepted', now() - interval '2 hours'),
    ('lab', 'hl7', 'DEMO-WARN-001', 'accepted_with_warnings', now() - interval '1 hour'),
    ('api', 'fhir', 'DEMO-REJ-001', 'rejected', now() - interval '30 minutes');

INSERT INTO validation_error (message_pk, rule_code, level, path, message, explanation)
SELECT m.id, v.rule_code, v.level, v.path, v.message, v.explanation
FROM message m
JOIN (VALUES
    ('DEMO-WARN-001', 'WRN-001', 'warning', 'OBR', 'нет сегмента OBR', 'В ORU^R01 желателен сегмент OBR.'),
    ('DEMO-REJ-001', 'REQ-007', 'error', 'Patient.gender', 'не заполнен пол', 'Укажите Patient.gender.'),
    ('DEMO-REJ-001', 'RNG-002', 'error', 'Observation.valueQuantity.value', 'значение вне диапазона', 'Пульс должен быть от 20 до 250.')
) AS v(control_id, rule_code, level, path, message, explanation)
  ON m.control_id = v.control_id;
