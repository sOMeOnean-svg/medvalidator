"""Таблицы базы данных (SQLAlchemy). Схему создают миграции Alembic, эти классы описывают её для кода."""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Index, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ValidationRule(Base):
    """Справочник правил: code - естественный ключ (REQ-001, RNG-002 ...)."""
    __tablename__ = "validation_rule"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    group_name: Mapped[str] = mapped_column(String(32))
    level: Mapped[str] = mapped_column(String(8), server_default="error")
    description: Mapped[str] = mapped_column(String(256))


class MessageRow(Base):
    """Одно проверенное сообщение (принятое, с предупреждениями или отклонённое)."""
    __tablename__ = "message"
    __table_args__ = (Index("ix_message_received_at", "received_at"), Index("ix_message_control_id", "control_id"))

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    source: Mapped[str] = mapped_column(String(128))
    fmt: Mapped[str] = mapped_column(String(8))
    control_id: Mapped[str] = mapped_column(String(128), server_default="")     # MSH-10 или id FHIR
    status: Mapped[str] = mapped_column(String(32))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ValidationErrorRow(Base):
    """Проблема сообщения: код правила, уровень, путь к полю, сообщение и пояснение (без персональных данных)."""
    __tablename__ = "validation_error"
    __table_args__ = (
        Index("ix_validation_error_message_pk", "message_pk"),
        Index("ix_validation_error_rule_code", "rule_code"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    message_pk: Mapped[int] = mapped_column(BigInteger, ForeignKey("message.id", ondelete="CASCADE"))
    rule_code: Mapped[str] = mapped_column(String(16), ForeignKey("validation_rule.code"))
    level: Mapped[str] = mapped_column(String(8))
    path: Mapped[str] = mapped_column(String(128))
    message: Mapped[str] = mapped_column(String(512))
    explanation: Mapped[str] = mapped_column(String(512), server_default="")


class PatientDirectory(Base):
    """Справочник пациентов, загруженный из 1С."""
    __tablename__ = "patient_directory"

    patient_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    family: Mapped[str] = mapped_column(String(128), server_default="")
    given: Mapped[str] = mapped_column(String(128), server_default="")
    birth_date: Mapped[str] = mapped_column(String(16), server_default="")
    gender: Mapped[str] = mapped_column(String(16), server_default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
