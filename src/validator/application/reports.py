"""Отчёты по результатам проверки: сводка за период и выгрузка в CSV."""
import csv
import io
from collections import Counter
from datetime import datetime, time, timedelta, timezone

STATUSES = ("accepted", "accepted_with_warnings", "rejected")
DEFAULT_DAYS = 30


def day_range(date_from, date_to, today):
    """Период [начало первого дня; начало дня после последнего) в UTC. По умолчанию - последние 30 суток."""
    date_to = date_to or today
    date_from = date_from or date_to - timedelta(days=DEFAULT_DAYS - 1)
    start = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=timezone.utc)
    return start, end


def build_summary(repo, start, end, top=10):
    messages = repo.messages_between(start, end)
    issues = repo.issues_between(start, end)
    by_status = Counter(m.status for m in messages)
    source_of = {m.id: m.source for m in messages}
    sources = {}
    for m in messages:
        row = sources.setdefault(m.source, {"source": m.source, "total": 0, "rejected": 0, "issues": 0})
        row["total"] += 1
        row["rejected"] += m.status == "rejected"
    for issue in issues:
        if issue.message_pk in source_of:
            sources[source_of[issue.message_pk]]["issues"] += 1
    return {
        "period": {"from": start.date().isoformat(), "to": (end - timedelta(days=1)).date().isoformat()},
        "total": len(messages),
        "by_status": {status: by_status.get(status, 0) for status in STATUSES},
        "top_rules": [{"code": code, "count": n} for code, n in Counter(i.rule_code for i in issues).most_common(top)],
        "by_source": sorted(sources.values(), key=lambda r: (-r["issues"], r["source"])),
    }


def summary_to_csv(summary):
    """CSV для 1С и Excel: разделитель «;». Записывать в файл нужно в кодировке utf-8-sig."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(["раздел", "название", "количество", "из них отклонено"])
    for status, count in summary["by_status"].items():
        writer.writerow(["статус", status, count, ""])
    for row in summary["top_rules"]:
        writer.writerow(["правило", row["code"], row["count"], ""])
    for row in summary["by_source"]:
        writer.writerow(["источник", row["source"], row["total"], row["rejected"]])
    return buffer.getvalue()
