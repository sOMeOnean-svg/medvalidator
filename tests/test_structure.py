from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYERS = ...


def test_layers_exist():
    for name in ["domain", "application", "infrastructure", "api"]:
        assert (ROOT / "src" / "validator" / name).is_dir()


def test_readme_exists():
    assert (ROOT / "README.md").is_file()
