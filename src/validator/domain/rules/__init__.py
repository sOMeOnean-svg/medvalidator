"""Реестр правил. Новое правило - функция (message, ctx) -> список Issue, добавляется в ALL_RULES."""
from validator.domain.rules.consistency import (check_duplicate_message, check_subject_exists, warn_no_obr,
                                                warn_unknown_patient)
from validator.domain.rules.encoding import check_encoding_declared, check_name_scripts, check_text_integrity
from validator.domain.rules.required import check_required
from validator.domain.rules.values import (check_formats, check_observation_dates, check_ranges,
                                           check_references)

ALL_RULES = [
    check_required, check_formats, check_references, check_ranges, check_observation_dates,
    check_duplicate_message, check_subject_exists, warn_no_obr, warn_unknown_patient,
    check_encoding_declared, check_text_integrity, check_name_scripts,
]
