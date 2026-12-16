"""Консольный интерфейс: python -m validator.cli file|folder|report|patients|import1c|export1c ...

file ПУТЬ [--source ИМЯ]   проверить один файл (HL7 или FHIR JSON)
folder ПАПКА               проверить все файлы .hl7, .json, .txt в папке
report [--from Д] [--to Д] [--csv ФАЙЛ]   сводка за период (даты ГГГГ-ММ-ДД)
patients ФАЙЛ.csv          загрузить справочник пациентов из 1С
import1c [--file ФАЙЛ]      то же, по умолчанию exchange/spravochnik_pacientov.csv
export1c [--from Д] [--to Д] [--dir ПАПКА]   выгрузить результаты проверки для 1С (два CSV в exchange/)
retry-pending               записать в базу результаты, сохранённые во временную папку при недоступной базе
"""
import os
import argparse
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from validator.application.patients import parse_patients_csv
from validator.application.ports import StorageError
from validator.application.process import process_message
from validator.application.reports import (STATUS_TEXT, build_summary, day_range, issues_to_csv, results_to_csv,
                                           summary_to_csv)
from validator.domain.models import Issue, Level
from validator.domain.rules import ALL_RULES
from validator.infrastructure.parsers import parse_message

SUFFIXES = {".hl7", ".json", ".txt"}


def _check_file(path, source, repo, config, out, spool=None):
    outcome = process_message(Path(path).read_bytes(), source, repo, parse_message, ALL_RULES, config, spool=spool)
    check = outcome.check
    errors = sum(1 for i in check.issues if i.level == Level.ERROR)
    title = "%s: %s (ошибок: %s, предупреждений: %s)"
    out(title % (Path(path).name, STATUS_TEXT[check.status.value], errors, len(check.issues) - errors))
    for issue in check.issues:
        out("  [%s] %s %s: %s" % ("E" if issue.level == Level.ERROR else "W", issue.code, issue.path, issue.message))
    if outcome.storage_error:
        out("  ВНИМАНИЕ: %s" % outcome.storage_error)
    return check.status.value, bool(outcome.storage_error)


def _folder(args, repo, config, out, spool=None):
    files = sorted(p for p in Path(args.path).iterdir() if p.is_file() and p.suffix.lower() in SUFFIXES)
    counts, storage_failed = {}, False
    for path in files:
        status, failed = _check_file(path, args.source, repo, config, out, spool)
        counts[status] = counts.get(status, 0) + 1
        storage_failed = storage_failed or failed
    out("обработано: %s, принято: %s, с предупреждениями: %s, отклонено: %s" % (
        len(files), counts.get("accepted", 0), counts.get("accepted_with_warnings", 0), counts.get("rejected", 0)))
    return 1 if storage_failed else 0


def _report(args, repo, out):
    start, end = day_range(_date(args.date_from), _date(args.date_to), datetime.now(timezone.utc).date())
    summary = build_summary(repo, start, end)
    out("период: %(from)s - %(to)s" % summary["period"])
    out("проверено: %s" % summary["total"])
    for status, count in summary["by_status"].items():
        out("  %s: %s" % (STATUS_TEXT[status], count))
    out("частые ошибки:")
    for row in summary["top_rules"]:
        out("  %s: %s" % (row["code"], row["count"]))
    out("по источникам:")
    for row in summary["by_source"]:
        out("  %s: сообщений %s, отклонено %s, проблем %s" % (row["source"], row["total"], row["rejected"],
                                                              row["issues"]))
    if args.csv:
        Path(args.csv).write_text(summary_to_csv(summary), encoding="utf-8-sig", newline="")
        out("CSV записан: %s" % args.csv)
    return 0


def _exchange_dir(override=None):
    return Path(override or os.environ.get("EXCHANGE_DIR") or Path(__file__).resolve().parents[2] / "exchange")


def _patients(path, repo, out):
    patients = parse_patients_csv(Path(path).read_bytes())
    out("справочник пациентов загружен: %s" % repo.replace_patients(patients))
    return 0


def _export1c(args, repo, out):
    start, end = day_range(_date(args.date_from), _date(args.date_to), datetime.now(timezone.utc).date())
    messages, issues = repo.messages_between(start, end), repo.issues_between(start, end)
    folder = _exchange_dir(args.dir)
    folder.mkdir(parents=True, exist_ok=True)
    files = {"rezultaty_proverki.csv": results_to_csv(messages, issues),
             "oshibki_proverki.csv": issues_to_csv(messages, issues)}
    for name, content in files.items():
        (folder / name).write_text(content, encoding="utf-8-sig", newline="")
        out("выгрузка для 1С: %s" % (folder / name))
    return 0


def _retry(spool, repo, out):
    saved, pending = 0, spool.pending()
    for token in pending:
        record = spool.read(token)
        issues = [Issue(i["code"], Level(i["level"]), i.get("path", ""), i.get("message", ""), i.get("explanation", ""))
                  for i in record["issues"]]
        repo.save_message(record["source"], record["fmt"], record["control_id"], record["status"], issues)
        spool.remove(token)
        saved += 1
        out("записано: %s (%s, %s)" % (Path(token).name, record["control_id"] or "без номера", record["status"]))
    out("записано в базу: %s из %s" % (saved, len(pending)))
    return 0


def _date(text):
    return date.fromisoformat(text) if text else None


def build_parser():
    parser = argparse.ArgumentParser(prog="validator")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("file", "folder"):
        item = sub.add_parser(name)
        item.add_argument("path")
        item.add_argument("--source", default="")
    report = sub.add_parser("report")
    report.add_argument("--from", dest="date_from")
    report.add_argument("--to", dest="date_to")
    report.add_argument("--csv")
    sub.add_parser("patients").add_argument("path")
    sub.add_parser("import1c").add_argument("--file")
    sub.add_parser("retry-pending")
    export = sub.add_parser("export1c")
    export.add_argument("--from", dest="date_from")
    export.add_argument("--to", dest="date_to")
    export.add_argument("--dir")
    return parser


def main(argv=None, repo=None, config=None, out=print, spool=None):
    args = build_parser().parse_args(argv)
    if repo is None:
        from validator.wiring import build_dependencies, build_spool
        repo, config = build_dependencies()
        spool = spool or build_spool()
    if args.cmd == "retry-pending" and spool is None:
        from validator.wiring import build_spool
        spool = build_spool()
    try:
        if args.cmd == "file":
            return 1 if _check_file(args.path, args.source, repo, config, out, spool)[1] else 0
        if args.cmd == "folder":
            return _folder(args, repo, config, out, spool)
        if args.cmd == "retry-pending":
            return _retry(spool, repo, out)
        if args.cmd == "report":
            return _report(args, repo, out)
        if args.cmd == "export1c":
            return _export1c(args, repo, out)
        if args.cmd == "import1c":
            return _patients(args.file or _exchange_dir() / "spravochnik_pacientov.csv", repo, out)
        return _patients(args.path, repo, out)
    except StorageError as exc:
        out("ОШИБКА: %s" % exc)
        return 1
    except (OSError, ValueError) as exc:
        out("ОШИБКА: %s" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
