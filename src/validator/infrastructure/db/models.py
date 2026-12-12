"""Таблицы базы данных (SQLAlchemy). Схему создаёт миграция Alembic, эти классы описывают её для кода."""
from datetime import datetime

from sqlalchemy import (BigInteger, CheckConstraint, DateTime, ForeignKey, Identity, Index, Integer, Numeric,
                        String, func)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ValidationRule(Base):
    """Справочник правил проверки; code - естественный ключ (REQ-001, RNG-101 ...)."""
    __tablename__ = "validation_rule"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    group_name: Mapped[str] = mapped_column(String(32))
    description: Mapped[str] = mapped_column(String(256))


class ObservationRef(Base):
    """Справочник наблюдений: код LOINC, единицы и допустимый диапазон."""
    __tablename__ = "observation_ref"
    __table_args__ = (CheckConstraint("min_value < max_value", name="ck_observation_ref_range"),)

    loinc_code: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    unit: Mapped[str] = mapped_column(String(32))
    min_value: Mapped[float] = mapped_column(Numeric(10, 2))
    max_value: Mapped[float] = mapped_column(Numeric(10, 2))


class ValidationRun(Base):
    """Один прогон проверки (один загруженный файл)."""
    __tablename__ = "validation_run"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    file_name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    patient_rows: Mapped[int] = mapped_column(Integer, server_default="0")
    observation_rows: Mapped[int] = mapped_column(Integer, server_default="0")
    error_count: Mapped[int] = mapped_column(Integer, server_default="0")


class ValidationErrorRow(Base):
    """Найденная ошибка с причиной: лист, строка, колонка, код правила и сообщение."""
    __tablename__ = "validation_error"
    __table_args__ = (
        Index("ix_validation_error_run_id", "run_id"),
        Index("ix_validation_error_rule_code", "rule_code"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    run_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("validation_run.id", ondelete="CASCADE"))
    rule_code: Mapped[str] = mapped_column(String(16), ForeignKey("validation_rule.code"))
    sheet: Mapped[str] = mapped_column(String(32))
    row_num: Mapped[int] = mapped_column(Integer)
    column_name: Mapped[str] = mapped_column(String(64))
    message: Mapped[str] = mapped_column(String(512))
