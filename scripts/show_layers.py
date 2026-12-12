"""Показывает слои проекта и проверяет, что зависимости идут в разрешённую сторону.

Запуск: python scripts/show_layers.py (код возврата 1, если найдено нарушение).
Правило: импорты внутри src/validator только абсолютные (from validator.domain import ...).
"""
import ast
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src" / "validator"
ALLOWED = {
    "domain": set(),
    "application": {"domain"},
    "infrastructure": {"domain", "application"},
    "api": {"domain", "application"},
}


def imported_names(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module == "validator":
                for alias in node.names:
                    yield "validator." + alias.name
            else:
                yield node.module


def find_violations():
    """Возвращает список строк вида 'domain/x.py: слой domain не должен импортировать application'."""
    problems = []
    for layer, allowed in ALLOWED.items():
        for path in sorted((SRC / layer).rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for name in imported_names(tree):
                parts = name.split(".")
                if len(parts) > 1 and parts[0] == "validator" and parts[1] in ALLOWED:
                    target = parts[1]
                    if target != layer and target not in allowed:
                        problems.append("%s: слой %s не должен импортировать %s"
                                        % (path.relative_to(SRC).as_posix(), layer, target))
    return problems


def main():
    print("Слои проекта (зависимость идёт только слева направо):")
    for layer, allowed in ALLOWED.items():
        files = len([p for p in (SRC / layer).rglob("*.py") if p.name != "__init__.py"])
        print("  %-15s файлов: %-3s зависит от: %s" % (layer, files, ", ".join(sorted(allowed)) or "-"))
    problems = find_violations()
    for p in problems:
        print("НАРУШЕНИЕ:", p)
    print("Нарушений нет" if not problems else "Нарушений: %s" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
