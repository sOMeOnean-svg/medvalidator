from datetime import datetime, timezone

from validator.domain.engine import decide_status, validate
from validator.domain.models import Context, Issue, Item, Level, Message, Status

CTX = Context(now=datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc))


def make_message(message_id="MSG1"):
    return Message(fmt="hl7", source="LAB", message_id=Item("MSH-10", message_id),
                   message_type=Item("MSH-9", "ORU^R01"))


def need_id(message, ctx):
    if not message.message_id.value:
        return [Issue("REQ-001", Level.ERROR, message.message_id.path, "нет номера сообщения", "укажите MSH-10")]
    return []


def always_warn(message, ctx):
    return [Issue("WRN-001", Level.WARNING, "OBR", "нет сегмента OBR")]


def test_good_message_is_accepted():
    issues = validate(make_message(), [need_id], CTX)
    assert issues == [] and decide_status(issues) == Status.ACCEPTED


def test_error_rejects_and_keeps_location():
    (issue,) = validate(make_message(""), [need_id], CTX)
    assert (issue.code, issue.path) == ("REQ-001", "MSH-10")
    assert issue.as_dict()["level"] == "error"
    assert decide_status([issue]) == Status.REJECTED


def test_only_warnings_give_accepted_with_warnings():
    assert decide_status(validate(make_message(), [always_warn], CTX)) == Status.WARNINGS


def test_error_wins_over_warning():
    issues = validate(make_message(""), [always_warn, need_id], CTX)
    assert [i.code for i in issues] == ["WRN-001", "REQ-001"]
    assert decide_status(issues) == Status.REJECTED


def test_new_rule_is_just_another_function_in_the_list():
    assert len(validate(make_message(""), [need_id, need_id, always_warn], CTX)) == 3
