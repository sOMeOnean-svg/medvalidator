"""схема под сообщения HL7/FHIR: message, validation_error с уровнем и путём, справочник пациентов

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

E, W = "error", "warning"
RULES = [
    ("PRS-001", "разбор", E, "Сообщение или файл пусто"),
    ("PRS-002", "разбор", E, "HL7 обрезано или неполно: нет MSH, PID или OBX"),
    ("PRS-003", "разбор", E, "FHIR: JSON не разбирается"),
    ("PRS-004", "разбор", E, "Неподдерживаемый тип сообщения или ресурса"),
    ("REQ-001", "обязательные поля", E, "Не заполнен номер сообщения"),
    ("REQ-002", "обязательные поля", E, "Не заполнен тип сообщения"),
    ("REQ-003", "обязательные поля", E, "Не заполнен идентификатор пациента"),
    ("REQ-004", "обязательные поля", E, "Не заполнена фамилия"),
    ("REQ-005", "обязательные поля", E, "Не заполнено имя"),
    ("REQ-006", "обязательные поля", E, "Не заполнена дата рождения"),
    ("REQ-007", "обязательные поля", E, "Не заполнен пол"),
    ("REQ-008", "обязательные поля", E, "Не заполнен код показателя"),
    ("REQ-009", "обязательные поля", E, "Не заполнено значение показателя"),
    ("REQ-010", "обязательные поля", E, "Не заполнены единицы измерения"),
    ("REQ-011", "обязательные поля", E, "Не заполнен статус показателя"),
    ("REQ-012", "обязательные поля", E, "Не указан пациент показателя (FHIR)"),
    ("FMT-001", "формат", E, "Неверный формат даты рождения"),
    ("FMT-002", "формат", E, "Значение показателя не является числом"),
    ("REF-001", "справочник", E, "Недопустимое значение пола"),
    ("REF-002", "справочник", W, "Неизвестный код показателя"),
    ("REF-003", "справочник", E, "Единицы не соответствуют коду показателя"),
    ("REF-004", "справочник", E, "Недопустимый статус показателя"),
    ("RNG-001", "диапазон", E, "Дата рождения в будущем или возраст больше предела"),
    ("RNG-002", "диапазон", E, "Значение вне допустимого диапазона"),
    ("RNG-003", "диапазон", E, "Верхнее давление не больше нижнего"),
    ("CON-001", "согласованность", E, "Номер сообщения уже принимался"),
    ("CON-002", "согласованность", E, "Пациент из ссылки не найден (FHIR Bundle)"),
    ("ENC-001", "кодировка", E, "Байты не декодируются в заявленной кодировке"),
    ("ENC-002", "кодировка", E, "Заявленная кодировка не совпадает с фактической"),
    ("ENC-003", "кодировка", E, "Признаки двойного перекодирования текста"),
    ("ENC-004", "кодировка", E, "Управляющие символы в значении"),
    ("ENC-005", "кодировка", W, "Кодировка в MSH-18 не указана"),
    ("ENC-006", "кодировка", W, "Смесь латиницы и кириллицы в одном слове имени"),
    ("WRN-001", "предупреждение", W, "В HL7 нет сегмента OBR"),
    ("WRN-002", "предупреждение", W, "Пациент не найден в справочнике 1С"),
]


def upgrade():
    # диапазоны теперь в config/ranges.yaml, прогоны заменены сообщениями; старые демонстрационные данные не нужны
    op.drop_table("validation_error")
    op.drop_table("validation_run")
    op.drop_table("observation_ref")
    op.execute("DELETE FROM validation_rule")
    op.add_column("validation_rule", sa.Column("level", sa.String(8), nullable=False, server_default="error"))
    rule = sa.table("validation_rule", sa.column("code", sa.String), sa.column("group_name", sa.String),
                    sa.column("level", sa.String), sa.column("description", sa.String))
    op.bulk_insert(rule, [{"code": c, "group_name": g, "level": lv, "description": d} for c, g, lv, d in RULES])

    op.create_table(
        "message",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("source", sa.String(128), nullable=False),
        sa.Column("fmt", sa.String(8), nullable=False),
        sa.Column("control_id", sa.String(128), nullable=False, server_default=""),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_message_received_at", "message", ["received_at"])
    op.create_index("ix_message_control_id", "message", ["control_id"])
    op.create_table(
        "validation_error",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("message_pk", sa.BigInteger(), nullable=False),
        sa.Column("rule_code", sa.String(16), nullable=False),
        sa.Column("level", sa.String(8), nullable=False),
        sa.Column("path", sa.String(128), nullable=False),
        sa.Column("message", sa.String(512), nullable=False),
        sa.Column("explanation", sa.String(512), nullable=False, server_default=""),
        sa.ForeignKeyConstraint(["message_pk"], ["message.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rule_code"], ["validation_rule.code"]),
    )
    op.create_index("ix_validation_error_message_pk", "validation_error", ["message_pk"])
    op.create_index("ix_validation_error_rule_code", "validation_error", ["rule_code"])
    op.create_table(
        "patient_directory",
        sa.Column("patient_id", sa.String(64), primary_key=True),
        sa.Column("family", sa.String(128), nullable=False, server_default=""),
        sa.Column("given", sa.String(128), nullable=False, server_default=""),
        sa.Column("birth_date", sa.String(16), nullable=False, server_default=""),
        sa.Column("gender", sa.String(16), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade():
    raise NotImplementedError("возврат к схеме 0001 не поддерживается: пересоздайте базу (docker compose down -v)")
