from datetime import datetime, timezone

from validator.domain.engine import validate
from validator.domain.models import Issue, Record

NOW = datetime(2026, 10, 24, 12, 0, tzinfo=timezone.utc)


def need_last_name(record, now):
    if not record.values.get("last_name"):
        return [Issue(record.sheet, record.row, "last_name", "REQ-001", "не заполнена фамилия")]
    return []


def test_no_issues_for_good_record():
    rec = Record("Пациент", 2, {"last_name": "Иванов"})
    assert validate([rec], [need_last_name], now=NOW) == []


def test_issue_has_location_and_code():
    rec = Record("Пациент", 3, {"last_name": ""})
    (issue,) = validate([rec], [need_last_name], now=NOW)
    assert (issue.sheet, issue.row, issue.column, issue.code) == ("Пациент", 3, "last_name", "REQ-001")
    assert issue.as_dict()["message"] == "не заполнена фамилия"


def test_all_rules_applied_to_all_records():
    recs = [Record("Пациент", 2, {}), Record("Пациент", 3, {})]
    assert len(validate(recs, [need_last_name, need_last_name], now=NOW)) == 4
