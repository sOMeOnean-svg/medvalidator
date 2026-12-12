from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEEDED = ["src/validator/domain", "src/validator/application",
          "src/validator/infrastructure", "src/validator/api",
          "tests", "config", "onec", "README.md"]

for item in NEEDED:
    print(("OK      " if (ROOT / item).exists() else "НЕТ     ") + item)
