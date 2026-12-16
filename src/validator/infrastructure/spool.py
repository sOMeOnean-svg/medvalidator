"""Временное хранилище результатов проверки в файлах: сюда пишется результат, если база недоступна."""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


class FileSpool:
    """Каждый результат - отдельный JSON-файл; имя начинается со времени, поэтому порядок записи сохраняется."""

    def __init__(self, folder):
        self.folder = Path(folder)

    def put(self, record):
        self.folder.mkdir(parents=True, exist_ok=True)
        name = "%s_%s.json" % (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f"), uuid.uuid4().hex[:8])
        path = self.folder / name
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
        temp.replace(path)
        return path

    def pending(self):
        return sorted(self.folder.glob("*.json")) if self.folder.is_dir() else []

    def read(self, token):
        return json.loads(Path(token).read_text(encoding="utf-8"))

    def remove(self, token):
        Path(token).unlink()
