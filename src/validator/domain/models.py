"""Базовые объекты домена. Не зависят ни от БД, ни от сети, ни от Excel."""
from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Record:
    """Одна строка входных данных: лист, номер строки Excel и значения по именам полей модели."""
    sheet: str
    row: int
    values: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Issue:
    """Одна найденная ошибка: где (лист, строка, колонка), какое правило (код), что случилось."""
    sheet: str
    row: int
    column: str
    code: str
    message: str

    def as_dict(self):
        return asdict(self)
