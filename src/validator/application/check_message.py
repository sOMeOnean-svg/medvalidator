"""Сценарий проверки одного сообщения. Парсер и правила передаются аргументами: слой не знает форматов."""
from validator.domain.engine import decide_status, validate
from validator.domain.models import CheckResult


def check_message(data, source, ctx, parse, rules):
    parsed = parse(data, source)
    issues = list(parsed.issues)
    if parsed.message is not None:
        issues.extend(validate(parsed.message, rules, ctx))
    return CheckResult(message=parsed.message, issues=tuple(issues), status=decide_status(issues))
