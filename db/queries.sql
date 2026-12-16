-- Запросы для отчётов по текущей схеме (message, validation_error, validation_rule).

-- 1. Сколько раз сработало каждое правило (правила без ошибок тоже попадают)
SELECT r.code, r.group_name, r.level, COUNT(e.id) AS hits
FROM validation_rule r
LEFT JOIN validation_error e ON e.rule_code = r.code
GROUP BY r.code, r.group_name, r.level
ORDER BY hits DESC, r.code;

-- 2. Ошибки и предупреждения последних сообщений с описанием правила
SELECT m.id AS message_id,
       m.control_id,
       m.source,
       m.fmt,
       m.status,
       m.received_at,
       e.rule_code,
       r.description,
       e.level,
       e.path,
       e.message
FROM message m
JOIN validation_error e ON e.message_pk = m.id
JOIN validation_rule r ON r.code = e.rule_code
ORDER BY m.received_at DESC, e.id
LIMIT 50;

-- 3. Сводка по сообщениям за последние 7 суток
SELECT m.status,
       COUNT(*) AS cnt,
       COUNT(*) FILTER (WHERE m.fmt = 'hl7') AS hl7,
       COUNT(*) FILTER (WHERE m.fmt = 'fhir') AS fhir
FROM message m
WHERE m.received_at >= now() - interval '7 days'
GROUP BY m.status
ORDER BY m.status;

-- 4. Топ источников с отклонениями
SELECT m.source,
       COUNT(*) AS total,
       COUNT(*) FILTER (WHERE m.status = 'rejected') AS rejected
FROM message m
GROUP BY m.source
ORDER BY rejected DESC, total DESC;
