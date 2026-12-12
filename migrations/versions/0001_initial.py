"""начальная схема: справочники, прогоны проверки, ошибки

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

RULES = [
    ("REQ-001", "обязательные поля", "Пациент: заполнен идентификатор"),
    ("REQ-002", "обязательные поля", "Пациент: заполнена фамилия"),
    ("REQ-003", "обязательные поля", "Пациент: заполнено имя"),
    ("REQ-004", "обязательные поля", "Пациент: заполнена дата рождения"),
    ("FMT-001", "формат", "Пациент: идентификатор из букв, цифр и дефиса, длина 1-32"),
    ("FMT-002", "формат", "Пациент: корректная дата рождения"),
    ("RNG-001", "диапазон", "Пациент: дата рождения не в будущем и не старше 130 лет"),
    ("REF-001", "справочник", "Пациент: пол из набора male, female, other, unknown"),
    ("DUP-001", "согласованность", "Пациент: идентификатор не повторяется на листе"),
    ("REQ-101", "обязательные поля", "Наблюдение: заполнены номер, пациент, код LOINC, значение, дата и время"),
    ("REF-101", "справочник", "Наблюдение: код LOINC есть в справочнике"),
    ("REF-102", "согласованность", "Наблюдение: пациент есть на листе Пациент"),
    ("FMT-101", "формат", "Наблюдение: значение является числом"),
    ("FMT-102", "формат", "Наблюдение: корректные дата и время"),
    ("REF-103", "справочник", "Наблюдение: единицы совпадают с ожидаемыми для кода"),
    ("REF-104", "справочник", "Наблюдение: статус из допустимого набора"),
    ("RNG-101", "диапазон", "Наблюдение: значение в допустимом диапазоне для кода"),
    ("RNG-102", "диапазон", "Наблюдение: дата и время не в будущем"),
    ("RNG-103", "согласованность", "Наблюдение: дата не раньше даты рождения пациента"),
    ("ENC-001", "кодировка", "Нет символа замены U+FFFD"),
    ("ENC-002", "кодировка", "Нет управляющих символов"),
    ("ENC-003", "кодировка", "Нет признаков неверной кодировки текста"),
    ("ENC-004", "кодировка", "Допустимая кодировка файла: UTF-8 или ASCII"),
]

OBSERVATIONS = [
    ("8867-4", "Пульс", "/min", 20, 300),
    ("8310-5", "Температура тела", "Cel", 30, 45),
    ("8480-6", "Систолическое давление", "mm[Hg]", 40, 300),
    ("8462-4", "Диастолическое давление", "mm[Hg]", 20, 200),
    ("59408-5", "Сатурация кислорода", "%", 50, 100),
]


def upgrade():
    rule = op.create_table(
        "validation_rule",
        sa.Column("code", sa.String(16), primary_key=True),
        sa.Column("group_name", sa.String(32), nullable=False),
        sa.Column("description", sa.String(256), nullable=False),
    )
    obs = op.create_table(
        "observation_ref",
        sa.Column("loinc_code", sa.String(16), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("unit", sa.String(32), nullable=False),
        sa.Column("min_value", sa.Numeric(10, 2), nullable=False),
        sa.Column("max_value", sa.Numeric(10, 2), nullable=False),
        sa.CheckConstraint("min_value < max_value", name="ck_observation_ref_range"),
    )
    op.create_table(
        "validation_run",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("patient_rows", sa.Integer(), server_default="0", nullable=False),
        sa.Column("observation_rows", sa.Integer(), server_default="0", nullable=False),
        sa.Column("error_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_table(
        "validation_error",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("run_id", sa.BigInteger(), nullable=False),
        sa.Column("rule_code", sa.String(16), nullable=False),
        sa.Column("sheet", sa.String(32), nullable=False),
        sa.Column("row_num", sa.Integer(), nullable=False),
        sa.Column("column_name", sa.String(64), nullable=False),
        sa.Column("message", sa.String(512), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["validation_run.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rule_code"], ["validation_rule.code"]),
    )
    op.create_index("ix_validation_error_run_id", "validation_error", ["run_id"])
    op.create_index("ix_validation_error_rule_code", "validation_error", ["rule_code"])

    op.bulk_insert(rule, [{"code": c, "group_name": g, "description": d} for c, g, d in RULES])
    op.bulk_insert(obs, [{"loinc_code": c, "name": n, "unit": u, "min_value": lo, "max_value": hi}
                         for c, n, u, lo, hi in OBSERVATIONS])


def downgrade():
    op.drop_index("ix_validation_error_rule_code", table_name="validation_error")
    op.drop_index("ix_validation_error_run_id", table_name="validation_error")
    op.drop_table("validation_error")
    op.drop_table("validation_run")
    op.drop_table("observation_ref")
    op.drop_table("validation_rule")
