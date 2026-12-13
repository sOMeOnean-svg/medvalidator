"""Прогон всех образцов из samples/ через парсер и правила; ожидания - в samples/expected.json."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from validator.application.check_message import check_message
from validator.domain.models import Context
from validator.domain.rules import ALL_RULES
from validator.infrastructure.config_loader import load_config
from validator.infrastructure.parsers import parse_message

ROOT = Path(__file__).resolve().parent.parent
CONFIG = load_config(ROOT / "config" / "ranges.yaml")
NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
CASES = json.loads((ROOT / "samples" / "expected.json").read_text(encoding="utf-8"))


def run(rel, seen=frozenset()):
    data = (ROOT / "samples" / rel).read_bytes()
    ctx = Context(now=NOW, config=CONFIG, seen_message_ids=seen)
    return check_message(data, "test", ctx, parse_message, ALL_RULES)


@pytest.mark.parametrize("case", CASES, ids=[c["file"] for c in CASES])
def test_sample(case):
    seen = frozenset()
    if case["after"]:
        seen = frozenset([run(case["after"]).message.message_id.value])
    result = run(case["file"], seen)
    assert result.status.value == case["status"]
    assert sorted({i.code for i in result.issues}) == case["codes"]


def test_valid_samples_have_no_errors_and_no_warnings():
    valid = [c for c in CASES if c["file"].startswith("valid/")]
    assert len(valid) == 5
    for case in valid:
        assert run(case["file"]).issues == ()


def test_every_issue_has_explanation_and_path():
    for case in CASES:
        for issue in run(case["file"]).issues:
            assert issue.path and issue.message and issue.explanation, (case["file"], issue.code)
