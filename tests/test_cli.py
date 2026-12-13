from pathlib import Path

from validator.infrastructure.config_loader import load_config
from validator.infrastructure.repositories.memory import InMemoryRepository
from validator.cli import main

ROOT = Path(__file__).resolve().parent.parent
CONFIG = load_config(ROOT / "config" / "ranges.yaml")


def run(argv, repo=None):
    lines = []
    code = main(argv, repo=repo or InMemoryRepository(), config=CONFIG, out=lines.append)
    return code, lines


def test_file_command_reports_status_and_issues():
    code, lines = run(["file", str(ROOT / "samples" / "invalid" / "hl7_pulse_too_high.hl7")])
    assert code == 0 and lines[0].startswith("hl7_pulse_too_high.hl7: отклонено (ошибок: 1")
    assert "RNG-002" in lines[1] and "OBX[1]-5" in lines[1]


def test_folder_command_processes_every_file_and_saves_all():
    repo = InMemoryRepository()
    code, lines = run(["folder", str(ROOT / "samples" / "valid")], repo)
    assert code == 0 and len(repo.messages) == 7
    assert lines[-1] == "обработано: 7, принято: 7, с предупреждениями: 0, отклонено: 0"


def test_missing_file_gives_exit_code_2():
    code, lines = run(["file", str(ROOT / "samples" / "no_such_file.hl7")])
    assert code == 2 and lines[0].startswith("ОШИБКА")


def test_report_command_writes_csv(tmp_path):
    repo = InMemoryRepository()
    run(["file", str(ROOT / "samples" / "valid" / "oru_r01.hl7")], repo)
    target = tmp_path / "summary.csv"
    code, lines = run(["report", "--csv", str(target)], repo)
    assert code == 0 and "проверено: 1" in lines
    assert target.read_bytes().startswith(b"\xef\xbb\xbf")        # UTF-8 с BOM: Excel и 1С читают без сюрпризов


def test_patients_command_loads_directory(tmp_path):
    source = tmp_path / "patients.csv"
    source.write_bytes("Код;Фамилия\r\nP001;Иванов\r\n".encode("utf-8-sig"))
    repo = InMemoryRepository()
    code, lines = run(["patients", str(source)], repo)
    assert code == 0 and repo.has_patient("P001") and lines == ["справочник пациентов загружен: 1"]
