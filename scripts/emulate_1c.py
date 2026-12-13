"""Эмулятор 1С: читает файл обмена так же, как обработка 1С (CSV, «;», UTF-8), и печатает таблицу.

Запуск: python scripts/emulate_1c.py exchange/rezultaty_proverki.csv
"""
import csv
import sys
from pathlib import Path


def read_table(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        return [row for row in csv.reader(source, delimiter=";")]


def format_table(rows):
    if not rows:
        return "(файл пуст)"
    columns = max(len(row) for row in rows)
    widths = [max(len(row[i]) if i < len(row) else 0 for row in rows) for i in range(columns)]
    lines = ["  ".join((row[i] if i < len(row) else "").ljust(widths[i]) for i in range(columns)).rstrip()
             for row in rows]
    return "\n".join(lines)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("использование: python scripts/emulate_1c.py ФАЙЛ.csv")
        return 2
    print(format_table(read_table(args[0])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
