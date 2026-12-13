"""Движок проверки. Правило - функция (message, ctx) -> список Issue; новое правило добавляется в список."""
from validator.domain.models import Level, Status


def validate(message, rules, ctx):
    issues = []
    for rule in rules:
        issues.extend(rule(message, ctx))
    return issues


def decide_status(issues):
    """Есть ошибка - отклонено; только предупреждения - принято с предупреждениями; иначе принято."""
    if any(issue.level == Level.ERROR for issue in issues):
        return Status.REJECTED
    if issues:
        return Status.WARNINGS
    return Status.ACCEPTED
