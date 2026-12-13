from datetime import timedelta
from pathlib import Path

from validator.infrastructure.config_loader import load_config

CONFIG = Path(__file__).resolve().parent.parent / "config" / "ranges.yaml"


def test_all_six_observations_present():
    assert set(load_config(CONFIG).ranges) == {"8310-5", "8867-4", "59408-5", "8480-6", "8462-4", "15074-8"}


def test_ranges_match_task():
    r = load_config(CONFIG).ranges
    assert (r["8310-5"].low, r["8310-5"].high) == (30, 45)
    assert (r["8867-4"].low, r["8867-4"].high) == (20, 250)
    assert (r["59408-5"].low, r["59408-5"].high) == (50, 100)
    assert (r["8480-6"].low, r["8480-6"].high) == (50, 250)
    assert (r["8462-4"].low, r["8462-4"].high) == (30, 150)
    assert (r["15074-8"].low, r["15074-8"].high) == (1, 40)


def test_units_and_limits():
    cfg = load_config(CONFIG)
    assert "Cel" in cfg.ranges["8310-5"].units and "°C" in cfg.ranges["8310-5"].units
    assert cfg.max_age_years == 130
    assert cfg.future_tolerance == timedelta(minutes=5)
    assert all(rng.low < rng.high for rng in cfg.ranges.values())
