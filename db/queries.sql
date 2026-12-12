-- 1. Группировка: сколько раз сработало каждое правило (LEFT JOIN: правила без ошибок тоже попадают в отчёт)
SELECT r.code, r.group_name, COUNT(e.id) AS errors
FROM validation_rule r
LEFT JOIN validation_error e ON e.rule_code = r.code
GROUP BY r.code, r.group_name
ORDER BY errors DESC, r.code;

-- 2. Соединение: ошибки последнего прогона с описанием правила
SELECT e.sheet, e.row_num, e.column_name, e.rule_code, r.description, e.message
FROM validation_error e
JOIN validation_rule r ON r.code = e.rule_code
WHERE e.run_id = (SELECT MAX(id) FROM validation_run)
ORDER BY e.sheet, e.row_num;

-- 3. Фильтр по времени: прогоны за последние 7 суток
SELECT id, file_name, created_at, error_count
FROM validation_run
WHERE created_at >= now() - interval '7 days'
ORDER BY created_at DESC;
