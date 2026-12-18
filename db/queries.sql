-- Отчётные запросы по схеме message, validation_error, validation_rule.

-- 1. Сводка по формату и статусу
SELECT fmt AS формат, status AS статус, COUNT(*) AS сообщений
FROM message
GROUP BY fmt, status
ORDER BY fmt, status;

-- 2. Наиболее частые правила
SELECT r.code AS код, r.group_name AS группа, r.level AS уровень, COUNT(e.id) AS срабатываний
FROM validation_rule r
JOIN validation_error e ON e.rule_code = r.code
GROUP BY r.code, r.group_name, r.level
ORDER BY срабатываний DESC, r.code
LIMIT 8;

-- 3. Срабатывания по группам правил (правила без срабатываний тоже учитываются)
SELECT r.group_name AS группа, COUNT(DISTINCT r.code) AS правил, COUNT(e.id) AS срабатываний
FROM validation_rule r
LEFT JOIN validation_error e ON e.rule_code = r.code
GROUP BY r.group_name
ORDER BY срабатываний DESC;

-- 4. Отклонённые сообщения за 7 суток с числом ошибок не менее 3
SELECT m.id, m.control_id AS номер, m.fmt AS формат, COUNT(e.id) AS ошибок
FROM message m
JOIN validation_error e ON e.message_pk = m.id AND e.level = 'error'
WHERE m.status = 'rejected' AND m.received_at >= now() - interval '7 days'
GROUP BY m.id, m.control_id, m.fmt
HAVING COUNT(e.id) >= 3
ORDER BY ошибок DESC, m.id
LIMIT 5;

-- 5. Доля отклонённых сообщений по источникам
SELECT source AS источник, COUNT(*) AS всего,
       COUNT(*) FILTER (WHERE status = 'rejected') AS отклонено,
       ROUND(100.0 * COUNT(*) FILTER (WHERE status = 'rejected') / COUNT(*), 1) AS доля_процентов
FROM message
GROUP BY source
ORDER BY доля_процентов DESC, источник;