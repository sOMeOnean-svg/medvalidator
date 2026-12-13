"""Справочник пациентов из 1С: CSV (разделитель «;», UTF-8), ключ - колонка «Код»."""
import csv
import io

from validator.application.ports import PatientRecord

COLUMNS = {"patient_id": "Код", "family": "Фамилия", "given": "Имя", "birth_date": "Дата рождения", "gender": "Пол"}


def parse_patients_csv(data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("файл справочника должен быть в кодировке UTF-8") from None
    reader = csv.DictReader(io.StringIO(text), delimiter=";")
    if COLUMNS["patient_id"] not in (reader.fieldnames or []):
        raise ValueError("в файле нет колонки «Код»")
    records = {}
    for row in reader:
        values = {key: (row.get(title) or "").strip() for key, title in COLUMNS.items()}
        if values["patient_id"]:
            records[values["patient_id"]] = PatientRecord(**values)
    return list(records.values())
