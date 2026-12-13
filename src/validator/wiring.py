"""Сборка зависимостей: настройки, хранилище и файл диапазонов. Единственное место, знающее обо всех слоях."""
import os
from pathlib import Path

from validator.infrastructure.config_loader import load_config
from validator.infrastructure.repositories import make_repository
from validator.settings import Settings

ROOT = Path(__file__).resolve().parents[2]


def build_dependencies():
    config_path = os.environ.get("CONFIG_PATH", str(ROOT / "config" / "ranges.yaml"))
    return make_repository(Settings.from_env()), load_config(config_path)
