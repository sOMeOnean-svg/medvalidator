"""HTTP-интерфейс (FastAPI). Хранилище, парсер, правила и настройки передаются в create_app."""
from datetime import date, datetime, timezone

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from validator.application.patients import parse_patients_csv
from validator.application.ports import StorageError
from validator.application.process import process_message
from validator.application.reports import build_summary, day_range, summary_to_csv
from validator.domain.models import Level


def outcome_to_dict(outcome):
    check = outcome.check
    errors = sum(1 for i in check.issues if i.level == Level.ERROR)
    return {
        "id": outcome.stored_id,
        "status": check.status.value,
        "format": check.message.fmt if check.message else "unknown",
        "message_id": check.message.message_id.value if check.message else "",
        "errors": errors,
        "warnings": len(check.issues) - errors,
        "issues": [issue.as_dict() for issue in check.issues],
        "stored": outcome.stored_id is not None,
        "storage_error": outcome.storage_error or None,
        "spooled": outcome.spooled,
    }


def create_app(repo, config, parse, rules, spool=None):
    app = FastAPI(title="Валидатор медицинских данных HL7/FHIR")

    @app.exception_handler(StorageError)
    async def storage_error(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=503)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/validate")
    async def validate(request: Request, source: str = ""):
        outcome = process_message(await request.body(), source, repo, parse, rules, config, spool=spool)
        return JSONResponse(outcome_to_dict(outcome), status_code=503 if outcome.storage_error else 200)

    @app.get("/messages/{message_pk}")
    def get_message(message_pk: int):
        found = repo.get_message(message_pk)
        if found is None:
            return JSONResponse({"detail": "сообщение не найдено"}, status_code=404)
        message, issues = found
        return {"id": message.id, "source": message.source, "format": message.fmt, "message_id": message.control_id,
                "status": message.status, "received_at": message.received_at.isoformat(),
                "issues": [{"code": i.rule_code, "level": i.level, "path": i.path, "message": i.message,
                            "explanation": i.explanation} for i in issues]}

    def summary_for(date_from, date_to):
        start, end = day_range(date_from, date_to, datetime.now(timezone.utc).date())
        return build_summary(repo, start, end)

    @app.get("/reports/summary")
    def summary(date_from: date | None = None, date_to: date | None = None):
        return summary_for(date_from, date_to)

    @app.get("/reports/summary.csv")
    def summary_csv(date_from: date | None = None, date_to: date | None = None):
        body = summary_to_csv(summary_for(date_from, date_to)).encode("utf-8-sig")
        return Response(body, media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="summary.csv"'})

    @app.post("/patients/import")
    async def import_patients(request: Request):
        try:
            patients = parse_patients_csv(await request.body())
        except ValueError as exc:
            return JSONResponse({"detail": str(exc)}, status_code=400)
        return {"imported": repo.replace_patients(patients)}

    return app
