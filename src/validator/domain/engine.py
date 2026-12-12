"""Движок проверки: применяет правила к записям. Правило - чистая функция (record, now) -> список Issue."""
from datetime import datetime, timezone


def validate(records, rules, now=None):
    now = now or datetime.now(timezone.utc)
    issues = []
    for record in records:
        for rule in rules:
            issues.extend(rule(record, now))
    return issues
