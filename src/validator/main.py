"""Точка запуска HTTP-сервиса: uvicorn validator.main:app --host 0.0.0.0 --port 8000"""
from validator.api.app import create_app
from validator.domain.rules import ALL_RULES
from validator.infrastructure.parsers import parse_message
from validator.wiring import build_dependencies, build_spool

_repo, _config = build_dependencies()
app = create_app(_repo, _config, parse_message, ALL_RULES, spool=build_spool())
