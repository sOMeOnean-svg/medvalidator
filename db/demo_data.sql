-- Демонстрационные данные для запросов. Скрипт можно запускать повторно: прежний демо-прогон удаляется.
DELETE FROM validation_run WHERE file_name = 'demo.xlsx';

WITH run AS (
    INSERT INTO validation_run (file_name, patient_rows, observation_rows, error_count)
    VALUES ('demo.xlsx', 3, 4, 4)
    RETURNING id
)
INSERT INTO validation_error (run_id, rule_code, sheet, row_num, column_name, message)
SELECT run.id, v.rule_code, v.sheet, v.row_num, v.column_name, v.message
FROM run,
     (VALUES
        ('REQ-002', 'Пациент', 3, 'last_name', 'не заполнена фамилия'),
        ('RNG-001', 'Пациент', 4, 'birth_date', 'дата рождения в будущем'),
        ('RNG-101', 'Наблюдение', 2, 'value', 'значение 720 вне диапазона [20; 300]'),
        ('REF-101', 'Наблюдение', 5, 'loinc_code', 'неизвестный код 0000-0')
     ) AS v(rule_code, sheet, row_num, column_name, message);
