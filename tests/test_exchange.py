from datetime import datetime, timezone
from pathlib import Path

from emulate_1c import format_table, read_table

from validator.cli import main
from validator.domain.models import Issue, Level
from validator.infrastructure.config_loader import load_config
from validator.infrastructure.repositories.memory import InMemoryRepository

ROOT = Path(__file__).resolve().parent.parent
CONFIG = load_config(ROOT / "config" / "ranges.yaml")
MOMENT = datetime(2026, 12, 12, 12, 30, tzinfo=timezone.utc)


def run(argv, repo):
    lines = []
    return main(argv, repo=repo, config=CONFIG, out=lines.append), lines


def filled_repo():
    repo = InMemoryRepository(clock=lambda: MOMENT)
    repo.save_message("lab", "hl7", "MSG1", "accepted", [])
    repo.save_message("lab", "hl7", "MSG2", "rejected", [
        Issue("RNG-002", Level.ERROR, "OBX[1]-5", "значение 720 вне диапазона [20; 250]", 'пояснение "в кавычках"'),
        Issue("WRN-001", Level.WARNING, "OBR", "нет сегмента OBR", "")])
    return repo


def test_import1c_loads_directory_from_file():
    repo = InMemoryRepository()
    code, lines = run(["import1c", "--file", str(ROOT / "exchange" / "spravochnik_pacientov_primer.csv")], repo)
    assert code == 0 and lines == ["справочник пациентов загружен: 3"]
    assert repo.has_patient("P001") and repo.has_patient("P003") and not repo.has_patient("P999")


def test_import1c_missing_file_gives_exit_code_2(tmp_path):
    code, lines = run(["import1c", "--file", str(tmp_path / "net_takogo.csv")], InMemoryRepository())
    assert code == 2 and lines[0].startswith("ОШИБКА")


def test_export1c_writes_two_utf8_bom_files(tmp_path):
    code, lines = run(["export1c", "--from", "2026-12-12", "--to", "2026-12-12", "--dir", str(tmp_path)],
                      filled_repo())
    assert code == 0 and len(lines) == 2
    results = (tmp_path / "rezultaty_proverki.csv").read_bytes()
    assert results.startswith(b"\xef\xbb\xbf")
    rows = read_table(tmp_path / "rezultaty_proverki.csv")
    assert rows[0] == ["Номер", "Источник", "Формат", "Номер сообщения", "Статус", "Дата и время (UTC)", "Ошибок",
                       "Предупреждений"]
    assert rows[1] == ["1", "lab", "hl7", "MSG1", "принято", "2026-12-12 12:30:00", "0", "0"]
    assert rows[2][4:] == ["отклонено", "2026-12-12 12:30:00", "1", "1"]


def test_issues_file_is_safe_for_line_by_line_reading(tmp_path):
    run(["export1c", "--dir", str(tmp_path)], filled_repo())
    rows = read_table(tmp_path / "oshibki_proverki.csv")
    assert len(rows) == 3 and all(len(row) == 8 for row in rows)           # «;» и кавычки в тексте не ломают колонки
    assert rows[1][3:6] == ["RNG-002", "ошибка", "OBX[1]-5"]
    assert rows[1][6] == "значение 720 вне диапазона [20, 250]" and rows[1][7] == "пояснение 'в кавычках'"
    assert rows[2][3:5] == ["WRN-001", "предупреждение"]
    raw = (tmp_path / "oshibki_proverki.csv").read_text(encoding="utf-8-sig")
    assert all(line.count(";") == 7 for line in raw.splitlines() if line)


def test_export_of_empty_period_has_only_header(tmp_path):
    run(["export1c", "--dir", str(tmp_path)], InMemoryRepository())
    assert len(read_table(tmp_path / "rezultaty_proverki.csv")) == 1


def test_emulator_prints_aligned_table(tmp_path):
    run(["export1c", "--dir", str(tmp_path)], filled_repo())
    text = format_table(read_table(tmp_path / "rezultaty_proverki.csv"))
    assert text.splitlines()[0].startswith("Номер") and "отклонено" in text
    assert format_table([]) == "(файл пуст)"
