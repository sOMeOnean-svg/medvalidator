"""Чтение config/ranges.yaml в объекты домена."""
from datetime import timedelta
from pathlib import Path

import yaml

from validator.domain.models import Config, Range


def load_config(path):
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    ranges = {}
    for code, item in data["observations"].items():
        ranges[str(code)] = Range(code=str(code), name=item["name"], units=tuple(item["units"]),
                                  low=float(item["low"]), high=float(item["high"]))
    return Config(
        ranges=ranges,
        max_age_years=int(data["patient"]["max_age_years"]),
        future_tolerance=timedelta(minutes=int(data["timing"]["future_tolerance_minutes"])),
    )
