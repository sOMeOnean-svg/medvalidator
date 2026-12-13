"""Предметные объекты. Не зависят ни от БД, ни от сети, ни от форматов файлов."""
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum


class Level(str, Enum):
    ERROR = "error"
    WARNING = "warning"


class Status(str, Enum):
    ACCEPTED = "accepted"
    WARNINGS = "accepted_with_warnings"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Issue:
    """Найденная проблема: код правила, уровень, путь к полю (PID-5, Patient.name), сообщение, пояснение."""
    code: str
    level: Level
    path: str
    message: str
    explanation: str = ""

    def as_dict(self):
        data = asdict(self)
        data["level"] = self.level.value
        return data


@dataclass(frozen=True)
class Item:
    """Значение поля и путь к нему в исходном сообщении. Пустая строка - поле не заполнено."""
    path: str
    value: str = ""


@dataclass(frozen=True)
class PatientData:
    identifier: Item
    family: Item
    given: Item
    birth_date: Item
    gender: Item
    resource_id: str = ""        # id ресурса FHIR (для ссылок Patient/<id>)


@dataclass(frozen=True)
class ObservationData:
    code: Item
    value: Item
    unit: Item
    status: Item
    subject: Item
    effective: Item = Item("OBX-14")     # дата и время показателя (необязательное поле)


@dataclass(frozen=True)
class Message:
    """Сообщение в едином виде: HL7 и FHIR парсеры приводят данные к этой форме, правила от формата не зависят."""
    fmt: str                      # "hl7" или "fhir"
    source: str                   # откуда пришло (MSH-3/MSH-4 или параметр источника)
    message_id: Item              # MSH-10 или id Bundle/ресурса
    message_type: Item            # MSH-9 или resourceType
    charset: Item = Item("MSH-18")
    patients: tuple = ()
    observations: tuple = ()
    in_bundle: bool = False
    has_obr: bool = True          # HL7: есть ли сегмент OBR


@dataclass(frozen=True)
class Range:
    code: str
    name: str
    units: tuple
    low: float
    high: float


@dataclass(frozen=True)
class Config:
    ranges: dict = field(default_factory=dict)          # код LOINC -> Range
    max_age_years: int = 130
    future_tolerance: timedelta = timedelta(minutes=5)


@dataclass(frozen=True)
class Context:
    """Всё внешнее, что нужно правилам: текущее время (UTC), настройки, справочник пациентов, прежние номера."""
    now: datetime
    config: Config = field(default_factory=Config)
    known_patients: frozenset = frozenset()
    seen_message_ids: frozenset = frozenset()


@dataclass(frozen=True)
class ParseResult:
    """Итог разбора: сообщение (None, если разобрать нельзя) и проблемы, найденные при разборе."""
    message: object = None
    issues: tuple = ()


@dataclass(frozen=True)
class CheckResult:
    message: object
    issues: tuple
    status: Status
