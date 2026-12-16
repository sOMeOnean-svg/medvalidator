"""Сценарий «принять сообщение»: проверить, сохранить результат, не потерять результат при отказе базы."""
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from validator.application.check_message import check_message
from validator.application.ports import StorageError
from validator.domain.models import CheckResult, Context, Level

log = logging.getLogger("validator")

SPOOLED_TEXT = ("база данных недоступна; результат проверки сохранён во временную папку, "
                "запишите его в базу командой retry-pending")


class SeenIds:
    """Ленивый набор уже принятых номеров сообщений: спрашивает хранилище только о нужном номере."""

    def __init__(self, repo):
        self._repo = repo

    def __contains__(self, control_id):
        return self._repo.is_accepted(control_id)


class KnownPatients:
    """Ленивый справочник пациентов из 1С; пустой справочник считается «не загруженным»."""

    def __init__(self, repo):
        self._repo = repo
        self._loaded = None

    def __bool__(self):
        if self._loaded is None:
            self._loaded = self._repo.has_patients()
        return self._loaded

    def __contains__(self, patient_id):
        return self._repo.has_patient(patient_id)


@dataclass(frozen=True)
class ProcessResult:
    stored_id: object              # номер записи в хранилище или None, если сохранить не удалось
    check: CheckResult
    storage_error: str = ""
    spooled: bool = False         # результат записан во временное хранилище и ждёт записи в базу


def describe(result, source):
    """Формат, источник и номер сообщения для записи; при неразобранном сообщении - запасные значения."""
    if result.message is None:
        return source or "unknown", "unknown", ""
    return result.message.source, result.message.fmt, result.message.message_id.value


def process_message(data, source, repo, parse, rules, config, now=None, spool=None):
    now = now or datetime.now(timezone.utc)
    try:
        ctx = Context(now=now, config=config, known_patients=KnownPatients(repo), seen_message_ids=SeenIds(repo))
        result = check_message(data, source, ctx, parse, rules)
        origin, fmt, control_id = describe(result, source)
        stored_id = repo.save_message(origin, fmt, control_id, result.status.value, result.issues)
    except StorageError as exc:
        log.error("хранилище недоступно: %s", exc)
        result = check_message(data, source, Context(now=now, config=config), parse, rules)
        if spool is not None:
            origin, fmt, control_id = describe(result, source)
            record = {"source": origin, "fmt": fmt, "control_id": control_id, "status": result.status.value,
                      "checked_at": now.isoformat(), "issues": [i.as_dict() for i in result.issues]}
            try:
                spool.put(record)
            except OSError as io_exc:
                log.error("временное хранилище недоступно: %s", io_exc)
            else:
                return ProcessResult(None, result, SPOOLED_TEXT, True)
        return ProcessResult(None, result, str(exc))
    errors = sum(1 for i in result.issues if i.level == Level.ERROR)
    log.info("сообщение %s: %s, ошибок %s, предупреждений %s", control_id or "-", result.status.value, errors,
             len(result.issues) - errors)
    return ProcessResult(stored_id, result)
