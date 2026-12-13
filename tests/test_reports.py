from datetime import date, datetime, timedelta, timezone

import pytest

from validator.application.patients import parse_patients_csv
from validator.application.reports import build_summary, day_range, summary_to_csv
from validator.domain.models import Issue, Level
from validator.infrastructure.repositories.memory import InMemoryRepository

DAY = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)


def issue(code, level=Level.ERROR):
    return Issue(code, level, "X", "m", "e")


def filled_repo():
    repo = InMemoryRepository()
    repo.clock = lambda: DAY
    repo.save_message("lab", "hl7", "A", "accepted", [])
    repo.save_message("lab", "hl7", "B", "rejected", [issue("RNG-002"), issue("REQ-007")])
    repo.save_message("ward", "fhir", "C", "rejected", [issue("RNG-002")])
    repo.save_message("ward", "fhir", "D", "accepted_with_warnings", [issue("WRN-001", Level.WARNING)])
    repo.clock = lambda: DAY - timedelta(days=60)
    repo.save_message("old", "hl7", "E", "rejected", [issue("REQ-001")])
    return repo


def period():
    return day_range(date(2026, 12, 1), date(2026, 12, 12), date(2026, 12, 12))


def test_day_range_includes_last_day_and_excludes_next():
    start, end = day_range(date(2026, 12, 10), date(2026, 12, 10), date(2026, 12, 12))
    assert (end - start) == timedelta(days=1)
    assert start <= datetime(2026, 12, 10, 23, 59, tzinfo=timezone.utc) < end


def test_default_period_is_last_30_days():
    start, end = day_range(None, None, date(2026, 12, 12))
    assert (end - start) == timedelta(days=30)
    assert end.date() == date(2026, 12, 13)


def test_summary_counts_and_period_filter():
    summary = build_summary(filled_repo(), *period())
    assert summary["total"] == 4                       # сообщение 60-дневной давности не входит
    assert summary["by_status"] == {"accepted": 1, "accepted_with_warnings": 1, "rejected": 2}
    assert summary["period"] == {"from": "2026-12-01", "to": "2026-12-12"}


def test_summary_top_rules_and_sources():
    summary = build_summary(filled_repo(), *period())
    assert summary["top_rules"][0] == {"code": "RNG-002", "count": 2}
    assert {r["code"] for r in summary["top_rules"]} == {"RNG-002", "REQ-007", "WRN-001"}
    lab = next(r for r in summary["by_source"] if r["source"] == "lab")
    assert (lab["total"], lab["rejected"], lab["issues"]) == (2, 1, 2)
    assert summary["by_source"][0]["source"] == "lab"  # больше всего проблем


def test_empty_period_gives_zeroes():
    summary = build_summary(InMemoryRepository(), *period())
    assert summary["total"] == 0 and summary["top_rules"] == [] and summary["by_source"] == []
    assert summary["by_status"] == {"accepted": 0, "accepted_with_warnings": 0, "rejected": 0}


def test_csv_uses_semicolons_and_has_all_sections():
    lines = summary_to_csv(build_summary(filled_repo(), *period())).split("\r\n")
    assert lines[0] == "раздел;название;количество;из них отклонено"
    assert "статус;rejected;2;" in lines and "правило;RNG-002;2;" in lines and "источник;lab;2;1" in lines


def test_patients_csv_from_1c():
    text = "Код;Фамилия;Имя;Дата рождения;Пол\r\nP001;Иванов;Пётр;1980-05-12;male\r\n;без кода;;;\r\n"
    data = text.encode("utf-8-sig")
    (record,) = parse_patients_csv(data)
    assert (record.patient_id, record.family, record.given, record.gender) == ("P001", "Иванов", "Пётр", "male")


def test_patients_csv_errors():
    for bad in ("Фамилия;Имя\r\nИванов;Пётр\r\n".encode("utf-8"), "Код\r\nP1\r\n".encode("cp1251")):
        with pytest.raises(ValueError):
            parse_patients_csv(bad)
