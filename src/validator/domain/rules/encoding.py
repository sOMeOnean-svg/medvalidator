"""Кодировки и целостность текста (ENC-003...ENC-006). ENC-001 и ENC-002 находит парсер: ему доступны байты."""
import re
import unicodedata

from validator.domain.rules.common import empty, error, warning


def _text_items(message):
    items = [message.message_id, message.message_type]
    for p in message.patients:
        items.extend([p.identifier, p.family, p.given, p.birth_date, p.gender])
    for o in message.observations:
        items.extend([o.code, o.value, o.unit, o.status, o.subject])
    return items


def looks_like_mojibake(text):
    """Текст в UTF-8, прочитанный как однобайтовая кодировка (двойное перекодирование)."""
    if not text or text.isascii():
        return False
    for encoding in ("cp1251", "latin-1", "cp1252"):
        try:
            fixed = text.encode(encoding).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if fixed != text:
            return True
    return False


def check_encoding_declared(message, ctx):
    if message.fmt == "hl7" and empty(message.charset):
        return [warning("ENC-005", message.charset.path, "кодировка в MSH-18 не указана",
                        "Укажите кодировку сообщения, например UNICODE UTF-8.")]
    return []


def check_text_integrity(message, ctx):
    issues = []
    for item in _text_items(message):
        if any(unicodedata.category(ch) == "Cc" and ch != "\t" for ch in item.value):
            issues.append(error("ENC-004", item.path, "в значении есть управляющие символы",
                                "Уберите служебные символы из текста."))
        elif looks_like_mojibake(item.value):
            issues.append(error("ENC-003", item.path, "признаки двойного перекодирования («кракозябры»)",
                                "Текст в UTF-8 прочитан как другая кодировка: перезапишите данные в UTF-8."))
    return issues


def _scripts(word):
    names = [unicodedata.name(ch, "") for ch in word]
    return any(n.startswith("LATIN") for n in names), any(n.startswith("CYRILLIC") for n in names)


def check_name_scripts(message, ctx):
    issues = []
    for p in message.patients:
        for item in (p.family, p.given):
            for word in re.findall(r"\w+", item.value):
                latin, cyrillic = _scripts(word)
                if latin and cyrillic:
                    issues.append(warning("ENC-006", item.path, "в одном слове смешаны латиница и кириллица",
                                          "Похоже на опечатку: буквы разных алфавитов выглядят одинаково."))
                    break
    return issues
